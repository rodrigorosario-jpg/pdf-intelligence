# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Metadados do documento (fornecedor, número da tabela, vigência, condições).

As frases procuradas vêm do vocabulário (defaults/vocabulary.toml). O que não for achado
sai como NOT_FOUND.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date

from ..core.config import Vocabulary
from ..core.contract import FieldValue, Origin, Source
from ..normalization.dates import first_date
from ..normalization.text import clean, fold, matches_any

NUMBERED = re.compile(r"^\d{1,2}[.)]\s+\S")
MAX_CONDITIONS = 30
SUPPLIER_CONFIDENCE = 0.6  # heurística (maior texto da primeira página): sempre conferir


@dataclass
class PageText:
    page: int
    lines: list[str]
    title_candidates: list[str] = field(default_factory=list)


@dataclass
class Metadata:
    supplier: FieldValue[str]
    table_number: FieldValue[str]
    effective_date: FieldValue[date]
    conditions: list[str]


def _table_number(lines: list[PageText], vocab: Vocabulary) -> FieldValue[str]:
    patterns = [re.compile(re.escape(fold(p)) + r"\w*\s*(\d+)") for p in vocab.metadata["table_number"]]
    replaces = [fold(p) for p in vocab.metadata["replaces"]]
    for page in lines:
        for line in page.lines:
            folded = fold(line)
            for phrase in replaces:
                folded = folded.split(phrase)[0]
            for pattern in patterns:
                if match := pattern.search(folded):
                    return FieldValue[str](
                        value=match.group(1),
                        raw=clean(line)[:200],
                        origin=Origin.EXTRACTED,
                        source=Source(page=page.page, extractor="metadata", evidence=clean(line)[:200]),
                    )
    return FieldValue[str].not_found()


def _effective_date(lines: list[PageText], vocab: Vocabulary) -> FieldValue[date]:
    found: Counter[date] = Counter()
    first: dict[date, tuple[int, str]] = {}
    for page in lines:
        for line in page.lines:
            if not matches_any(line, vocab.metadata["effective_date"]):
                continue
            if (when := first_date(line)) is not None:
                found[when] += 1
                first.setdefault(when, (page.page, clean(line)[:200]))
    if not found:
        return FieldValue[date].not_found()
    when = found.most_common(1)[0][0]
    page_number, evidence = first[when]
    return FieldValue[date](
        value=when,
        raw=evidence,
        origin=Origin.NORMALIZED,
        source=Source(page=page_number, extractor="metadata", evidence=evidence),
    )


def _supplier(lines: list[PageText], vocab: Vocabulary) -> FieldValue[str]:
    if not lines:
        return FieldValue[str].not_found()
    first = lines[0]
    skip = vocab.metadata["table_number"] + vocab.metadata["effective_date"]
    for candidate in first.title_candidates:
        if not matches_any(candidate, skip) and any(ch.isalpha() for ch in candidate):
            return FieldValue[str](
                value=clean(candidate),
                raw=candidate,
                origin=Origin.EXTRACTED,
                confidence=SUPPLIER_CONFIDENCE,
                source=Source(page=first.page, extractor="metadata", evidence=candidate[:200]),
            )
    return FieldValue[str].not_found()


def _conditions(lines: list[PageText], vocab: Vocabulary) -> list[str]:
    for page in lines:
        for i, line in enumerate(page.lines):
            if not matches_any(line, vocab.metadata["conditions_heading"]):
                continue
            items = []
            for nxt in page.lines[i + 1 :]:
                if not NUMBERED.match(nxt):
                    break
                items.append(clean(nxt)[:200])
            return items[:MAX_CONDITIONS]
    return []


def extract_metadata(pages: list[PageText], vocab: Vocabulary) -> Metadata:
    return Metadata(
        supplier=_supplier(pages, vocab),
        table_number=_table_number(pages, vocab),
        effective_date=_effective_date(pages, vocab),
        conditions=_conditions(pages, vocab),
    )
