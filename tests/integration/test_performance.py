# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Orçamento de tempo. Valores folgados (CI é mais lento), medidos em docs/TESTING.md."""

from __future__ import annotations

import time

import pytest

from pdf_intelligence.core.config import Settings
from pdf_intelligence.pipeline import build_pipeline
from tests.conftest import REAL_PDF, PdfMaker, needs_real_sample, needs_tesseract

NATIVE_PAGE_BUDGET_S = 1.0
REAL_SAMPLE_BUDGET_S = 15.0


def test_native_page_is_fast(make_pdf: PdfMaker, settings: Settings) -> None:
    lines = [(40, 100 + 14 * i, f"P-{i:03d}  Produto {i}", "Helvetica", 9) for i in range(40)]
    prices = [(300, 100 + 14 * i, f"{1000 + i},00", "Helvetica", 9) for i in range(40)]
    pdf = make_pdf([lines + prices])
    pipeline = build_pipeline(settings, use_llm=False)
    start = time.perf_counter()
    result = pipeline.process(pdf)
    assert time.perf_counter() - start < NATIVE_PAGE_BUDGET_S
    assert len(result.items) == 40


@needs_real_sample
@needs_tesseract
@pytest.mark.slow
def test_real_sample_with_ocr_within_budget(settings: Settings) -> None:
    start = time.perf_counter()
    build_pipeline(settings, use_llm=False).process(REAL_PDF)
    assert time.perf_counter() - start < REAL_SAMPLE_BUDGET_S
