# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Orquestra as camadas para um documento e para um lote.

ingestão -> classificação -> extração (layout, OCR, IA) -> interpretação -> normalização
-> validação -> saída. Cada camada recebe o que precisa por parâmetro (injeção de
dependência), então dá para trocar o OCR ou a IA, ou testar com dublês.
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

from .classification.pages import classify_page, needs_ocr
from .core.config import LlmMode, LlmProvider, Settings
from .core.contract import (
    DocumentInfo,
    ExtractionResult,
    FailedDocument,
    Issue,
    IssueCode,
    Metrics,
    PageKind,
    PageReport,
    Severity,
    UnresolvedValue,
    ValidationStatus,
)
from .core.errors import ConfigurationError, LlmError, OcrError, PdfIntelligenceError
from .core.observability import StageTimer, document_context, log_event, new_run_id, run_context
from .extraction.geometry import Word
from .extraction.layout_reader import LayoutReader
from .extraction.ocr import OcrEngine, TesseractOcr
from .extraction.rows import Cell, PageExtraction, RawRow
from .ingestion.reader import PageData, count_pages, open_pages
from .ingestion.validation import VerifiedFile, verify_file
from .interpretation.adjustments import Draft, apply_corrections, apply_footnotes
from .interpretation.identity import resolve_identity
from .interpretation.metadata import PageText, extract_metadata
from .interpretation.reconcile import reconcile
from .normalization.items import build_item
from .normalization.money import NumberLocale, detect_locale
from .output.report import LLM_FAILURE
from .validation.rules import validate

UNRESOLVED_REASON = "Valor com formato de preço que não foi ligado a nenhum item"


class PageReader(Protocol):
    name: str

    def read(self, pdf_path: Path, page_number: int) -> PageExtraction: ...


@dataclass
class _PageOutcome:
    extraction: PageExtraction
    report: PageReport
    issues: list[Issue]
    llm: PageExtraction | None = None


@dataclass
class BatchResult:
    results: list[ExtractionResult] = field(default_factory=list)
    failures: list[FailedDocument] = field(default_factory=list)


def _inside(word: Word, boxes: tuple[tuple[float, float, float, float], ...]) -> bool:
    cx, cy = word.center_x, (word.top + word.bottom) / 2
    return any(x0 <= cx <= x1 and top <= cy <= bottom for x0, top, x1, bottom in boxes)


def _page_issue(code: IssueCode, severity: Severity, message: str, page: int) -> Issue:
    return Issue(code=code, severity=severity, message=message, page=page)


class Pipeline:
    def __init__(
        self,
        settings: Settings,
        layout: LayoutReader,
        ocr: OcrEngine | None = None,
        llm: PageReader | None = None,
    ) -> None:
        self._settings = settings
        self._layout = layout
        self._ocr = ocr
        self._llm = llm

    # ------------------------------------------------------------------ páginas
    def _words(
        self, file: VerifiedFile, page: PageData, kind: PageKind, issues: list[Issue]
    ) -> tuple[list[Word], list[str]]:
        native = list(page.words)
        if not needs_ocr(kind):
            return native, ["layout"]
        if self._ocr is None:
            issues.append(
                _page_issue(
                    IssueCode.PAGE_FAILED,
                    Severity.WARNING,
                    "Página precisa de OCR, mas o OCR não está disponível",
                    page.number,
                )
            )
            return (native if kind is PageKind.MIXED else []), ["layout"]
        try:
            ocr_words = self._ocr.read_page(file.path, page.number)
        except OcrError as exc:
            issues.append(_page_issue(IssueCode.PAGE_FAILED, Severity.WARNING, str(exc), page.number))
            log_event("ocr_failed", logging.WARNING, page=page.number, error_type=type(exc).__name__)
            return (native if kind is PageKind.MIXED else []), ["layout"]
        if kind is PageKind.MIXED:  # texto nativo fora das imagens + OCR dentro delas
            words = [w for w in native if not _inside(w, page.image_boxes)]
            words += [w for w in ocr_words if _inside(w, page.image_boxes)]
            return words, ["layout", "ocr"]
        return ocr_words, ["layout", "ocr"]

    def _wants_llm(self, extraction: PageExtraction, kind: PageKind) -> bool:
        if self._llm is None or kind is PageKind.EMPTY:
            return False
        if self._settings.llm.mode is LlmMode.ALWAYS:
            return True
        low = self._settings.validation.ocr_min_confidence
        doubtful = any(r.price.confidence is not None and r.price.confidence < low for r in extraction.rows)
        return not extraction.rows or bool(extraction.unresolved) or doubtful

    def _page(self, file: VerifiedFile, page: PageData) -> _PageOutcome:
        start = time.perf_counter()
        issues: list[Issue] = []
        kind = classify_page(page)
        words, extractors = self._words(file, page, kind, issues)
        extraction = self._layout.read(words, page.number)
        llm_result = None
        if self._llm is not None and self._wants_llm(extraction, kind):
            try:
                llm_result = self._llm.read(file.path, page.number)
                extractors.append(self._llm.name)
            except LlmError as exc:
                issues.append(
                    _page_issue(IssueCode.PAGE_FAILED, Severity.WARNING, f"{LLM_FAILURE}: {exc}", page.number)
                )
                log_event("llm_failed", logging.WARNING, page=page.number, error_type=type(exc).__name__)
        if needs_ocr(kind) and not extraction.rows and not (llm_result and llm_result.rows):
            issues.append(
                _page_issue(
                    IssueCode.PAGE_WITHOUT_ITEMS,
                    Severity.WARNING,
                    "Página escaneada sem nenhum preço reconhecido; conferir à mão",
                    page.number,
                )
            )
        elapsed = round((time.perf_counter() - start) * 1000, 1)
        report = PageReport(
            number=page.number,
            kind=kind,
            extractors=extractors,
            items=len(extraction.rows),
            duration_ms=elapsed,
        )
        log_event(
            "page_finished",
            page=page.number,
            kind=kind.value,
            rows=len(extraction.rows),
            words=len(words),
            extractors=extractors,
            duration_ms=elapsed,
        )
        return _PageOutcome(extraction, report, issues, llm_result)

    # --------------------------------------------------------------- documento
    def process(
        self, path: Path, base_dir: Path | None = None, run_id: str | None = None
    ) -> ExtractionResult:
        run = run_id or new_run_id()
        timer = StageTimer()
        with run_context(run):
            with timer.stage("ingestion"):
                file = verify_file(path, self._settings.limits, base_dir)
                page_count = count_pages(file, self._settings.limits)
            with document_context(file.document_id):
                log_event("document_started", pages=page_count, bytes=file.size)
                with timer.stage("extraction"), open_pages(file) as pages:
                    outcomes = [self._page(file, page) for page in pages]
                with timer.stage("interpretation"):
                    result = self._assemble(run, file, page_count, outcomes, timer)
                log_event(
                    "document_finished",
                    items=result.metrics.items,
                    needs_review=result.metrics.needs_review,
                    unresolved=result.metrics.unresolved_values,
                    duration_ms=timer.durations_ms,
                )
                return result

    def _rows(self, outcomes: list[_PageOutcome], locale: NumberLocale) -> list[RawRow]:
        rows: list[RawRow] = []
        for outcome in outcomes:
            if outcome.llm is not None:
                rows.extend(reconcile(outcome.extraction, outcome.llm, locale, self._settings.vocabulary))
            else:
                rows.extend(outcome.extraction.rows)
        return rows

    def _assemble(
        self, run: str, file: VerifiedFile, page_count: int, outcomes: list[_PageOutcome], timer: StageTimer
    ) -> ExtractionResult:
        vocab = self._settings.vocabulary
        samples = [r.price.text for o in outcomes for r in o.extraction.rows]
        locale = detect_locale(samples)
        rows = self._rows(outcomes, locale)
        resolved = resolve_identity(rows)
        prefix = file.document_id[:8]
        drafts = [
            Draft(build_item(f"{prefix}-{n:04d}", r, locale, vocab), r.row) for n, r in enumerate(resolved, 1)
        ]
        footnotes = {o.extraction.page: o.extraction.footnotes for o in outcomes}
        drafts = apply_footnotes(drafts, footnotes, locale, vocab)
        corrections = [(o.extraction.page, c) for o in outcomes for c in o.extraction.corrections]
        drafts, report = apply_corrections(drafts, corrections, locale, vocab)
        with timer.stage("validation"):
            items = validate(drafts, self._settings.validation)
        metadata = extract_metadata(
            [
                PageText(o.extraction.page, o.extraction.text_lines, o.extraction.title_candidates)
                for o in outcomes
            ],
            vocab,
        )
        unresolved = [
            UnresolvedValue(text=c.text[:200], page=o.extraction.page, bbox=c.bbox, reason=UNRESOLVED_REASON)
            for o in outcomes
            for c in _dedupe(o.extraction.unresolved)
        ]
        issues = [i for o in outcomes for i in o.issues] + report.issues
        if unresolved:
            issues.append(
                Issue(
                    code=IssueCode.UNASSIGNED_VALUE,
                    severity=Severity.WARNING,
                    message=f"{len(unresolved)} valor(es) com cara de preço sem item; ver Pendências",
                )
            )
        notes = [n for o in outcomes for n in o.extraction.footnotes.values()] + report.notes
        return ExtractionResult(
            run_id=run,
            generated_at=datetime.now(UTC),
            document=DocumentInfo(
                document_id=file.document_id,
                file_name=file.path.name,
                sha256=file.sha256,
                page_count=page_count,
                supplier=metadata.supplier,
                table_number=metadata.table_number,
                effective_date=metadata.effective_date,
                conditions=metadata.conditions,
                notes=[n[:200] for n in notes],
            ),
            pages=[o.report for o in outcomes],
            items=items,
            unresolved=unresolved,
            issues=issues,
            metrics=Metrics(
                items=len(items),
                valid=sum(1 for i in items if i.validation_status is ValidationStatus.VALID),
                needs_review=sum(1 for i in items if i.validation_status is ValidationStatus.NEEDS_REVIEW),
                without_price=sum(1 for i in items if i.price.value is None),
                unresolved_values=len(unresolved),
                duration_ms=dict(timer.durations_ms),
            ),
        )

    # -------------------------------------------------------------------- lote
    def process_batch(self, paths: list[Path], base_dir: Path | None = None) -> BatchResult:
        """Um documento com problema vira ``FailedDocument``; o lote continua."""
        run = new_run_id()
        batch = BatchResult()
        with run_context(run):
            for path in paths:
                try:
                    batch.results.append(self.process(path, base_dir, run))
                except PdfIntelligenceError as exc:
                    log_event("document_failed", logging.WARNING, error_type=type(exc).__name__)
                    batch.failures.append(
                        FailedDocument(
                            run_id=run,
                            file_name=path.name,
                            error_type=type(exc).__name__,
                            message=str(exc)[:300],
                        )
                    )
        return batch


def _dedupe(cells: list[Cell]) -> list[Cell]:
    seen: set[tuple[str, tuple[float, float, float, float] | None]] = set()
    out = []
    for c in cells:
        if (c.text, c.bbox) not in seen:
            seen.add((c.text, c.bbox))
            out.append(c)
    return out


def build_pipeline(settings: Settings, use_llm: bool | None = None) -> Pipeline:
    """Monta o pipeline com as implementações padrão (tesseract e o modelo configurado)."""
    try:
        ocr: OcrEngine | None = TesseractOcr(settings.ocr, settings.limits)
    except ConfigurationError:
        log_event("ocr_unavailable", logging.WARNING)
        ocr = None
    llm: PageReader | None = None
    if settings.llm.enabled if use_llm is None else use_llm:
        llm = _llm_reader(settings)
    return Pipeline(settings, LayoutReader(settings.vocabulary), ocr, llm)


def _llm_reader(settings: Settings) -> PageReader:
    if settings.llm.provider is LlmProvider.GEMINI:
        from .extraction.gemini import GeminiPageReader

        return GeminiPageReader(settings.llm, settings.limits)
    from .extraction.llm import ClaudePageReader

    return ClaudePageReader(settings.llm, settings.limits)
