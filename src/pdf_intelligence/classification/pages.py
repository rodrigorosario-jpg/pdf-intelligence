# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Classifica a página por características medidas, não por palavras esperadas."""

from __future__ import annotations

from ..core.contract import PageKind
from ..ingestion.reader import PageData

MIN_WORDS_FOR_TEXT = 3
SCANNED_IMAGE_RATIO = 0.5  # imagem cobrindo metade da página ou mais
BROKEN_TEXT_RATIO = 0.10  # mais de 10% das palavras com glifo sem Unicode


def classify_page(page: PageData) -> PageKind:
    has_text = len(page.words) >= MIN_WORDS_FOR_TEXT
    big_image = page.image_area_ratio >= SCANNED_IMAGE_RATIO
    if has_text and page.broken_glyph_ratio > BROKEN_TEXT_RATIO:
        return PageKind.BROKEN_TEXT
    if has_text and big_image:
        return PageKind.MIXED
    if has_text:
        return PageKind.NATIVE_TEXT
    if page.image_boxes:
        return PageKind.SCANNED
    return PageKind.EMPTY


def needs_ocr(kind: PageKind) -> bool:
    return kind in (PageKind.SCANNED, PageKind.MIXED, PageKind.BROKEN_TEXT)
