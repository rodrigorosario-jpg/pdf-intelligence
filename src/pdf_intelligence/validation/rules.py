# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Regras de validação. Cada regra só ACRESCENTA avisos; quem decide o status é ``finalize``.

Um item vai para conferência (NEEDS_REVIEW) quando tem aviso de severidade WARNING ou
ERROR, ou quando o preço não pôde ser lido. Os limiares vêm da configuração e foram
calibrados no benchmark (ver docs/DECISIONS.md).
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from decimal import Decimal
from statistics import median

from ..core.config import ValidationSettings
from ..core.contract import Availability, Issue, IssueCode, PriceItem, Severity, ValidationStatus
from ..interpretation.adjustments import Draft
from ..normalization.text import fold

MIN_ITEMS_FOR_DOCUMENT_OUTLIER = 2


def _issue(item: PriceItem, code: IssueCode, severity: Severity, message: str) -> None:
    page = item.price.source.page if item.price.source else None
    item.issues.append(Issue(code=code, severity=severity, message=message, page=page))


def check_outliers(drafts: Iterable[Draft], settings: ValidationSettings) -> None:
    """Compara os preços da MESMA linha impressa (várias colunas de preço do mesmo produto).

    Não compara produtos diferentes entre si: um pufe e um sofá na mesma coluna têm preços
    muito diferentes e isso é normal.
    """
    lines: dict[tuple[int, str, float], list[PriceItem]] = defaultdict(list)
    for d in drafts:
        bbox = d.row.price.bbox
        if bbox is None or d.item.price.value is None:
            continue
        lines[(d.row.page, d.row.group_id, round(bbox[1]))].append(d.item)
    for items in lines.values():
        if len(items) < 3:
            continue
        values = [i.price.value for i in items if i.price.value is not None]
        mid = Decimal(median(values))
        for item in items:
            value = item.price.value
            if value is None or mid == 0:
                continue
            ratio = float(value / mid)
            if ratio > settings.outlier_ratio or ratio < 1 / settings.outlier_ratio:
                hint = "×10" if ratio < 1 else "÷10"
                _issue(
                    item,
                    IssueCode.PRICE_OUTLIER,
                    Severity.WARNING,
                    f"Preço muito diferente das outras variações da mesma linha (mediana {mid:.2f}); "
                    f"talvez falte ou sobre um dígito ({hint})",
                )


def check_document_outliers(items: list[PriceItem], settings: ValidationSettings) -> None:
    """Preço absurdo para o documento todo (ex.: 0,01 numa tabela de milhares): quase sempre é
    um valor que não é preço de produto (frase, rodapé) ou um erro grosseiro de leitura."""
    values = [i.price.value for i in items if i.price.value is not None and i.price.value > 0]
    if len(values) < MIN_ITEMS_FOR_DOCUMENT_OUTLIER:
        return
    mid = Decimal(median(values))
    for item in items:
        value = item.price.value
        if value is None or mid == 0:
            continue
        ratio = float(value / mid)
        if ratio > settings.document_outlier_ratio or ratio < 1 / settings.document_outlier_ratio:
            _issue(
                item,
                IssueCode.PRICE_OUTLIER,
                Severity.WARNING,
                f"Preço fora da escala do documento (mediana {mid:.2f})",
            )


def check_ocr_confidence(items: Iterable[PriceItem], settings: ValidationSettings) -> None:
    """Menor confiança do OCR entre os campos do item. Só o preço não basta: na calibração, os
    erros eram quase todos no nome ou na variação (ver benchmarks/reports/calibracao_ocr.md)."""
    for item in items:
        raw = [item.price.confidence, item.product_name.confidence, item.product_code.confidence]
        raw += [v.value.confidence for v in item.variation]
        confs = [c for c in raw if c is not None]
        if confs and min(confs) < settings.ocr_min_confidence:
            _issue(
                item,
                IssueCode.LOW_OCR_CONFIDENCE,
                Severity.WARNING,
                f"Leitura por OCR com confiança baixa ({min(confs):.2f})",
            )


def check_duplicates(items: list[PriceItem]) -> None:
    seen: dict[tuple[str, str, str, str], PriceItem] = {}
    for item in items:
        key = (
            fold(item.product_code.value or ""),
            fold(item.product_name.value or ""),
            fold(item.variation_label),
            str(item.valid_from.value or ""),
        )
        if key in seen:
            other = seen[key]
            same = other.price.value == item.price.value
            for target in (item, other):
                if any(i.code is IssueCode.DUPLICATE_ITEM for i in target.issues):
                    continue
                _issue(
                    target,
                    IssueCode.DUPLICATE_ITEM,
                    Severity.WARNING,
                    "Item repetido no documento" + ("" if same else " com preços diferentes"),
                )
        else:
            seen[key] = item


def check_missing_identity(items: Iterable[PriceItem]) -> None:
    for item in items:
        if item.product_name.value is None and item.product_code.value is None:
            _issue(
                item,
                IssueCode.UNASSIGNED_VALUE,
                Severity.WARNING,
                "Preço sem produto identificado (nem nome nem código)",
            )


def finalize(items: Iterable[PriceItem]) -> None:
    for item in items:
        blocking = any(i.severity in (Severity.WARNING, Severity.ERROR) for i in item.issues)
        unreadable = item.availability is Availability.UNREADABLE
        item.validation_status = (
            ValidationStatus.NEEDS_REVIEW if blocking or unreadable else ValidationStatus.VALID
        )


def validate(drafts: list[Draft], settings: ValidationSettings) -> list[PriceItem]:
    items = [d.item for d in drafts]
    check_outliers(drafts, settings)
    check_document_outliers(items, settings)
    check_ocr_confidence(items, settings)
    check_duplicates(items)
    check_missing_identity(items)
    finalize(items)
    return items
