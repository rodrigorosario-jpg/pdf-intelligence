# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Layouts sintéticos de desenvolvimento, gerados na hora: cada um tem de bater 100% com o gabarito.

Funciona como teste de regressão do benchmark: se uma mudança piorar um layout, o CI quebra.
O conjunto de validação cega (holdout) NÃO entra aqui de propósito.
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from pdf_intelligence.core.config import Settings

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "benchmarks"))

import evaluate  # noqa: E402
import generate_dataset  # noqa: E402
from tests.conftest import has_tesseract  # noqa: E402

SCANNED = {"t_scanned_grid"}


def _cases() -> list[Any]:
    cases = []
    for template in generate_dataset.DEV:
        marks = [pytest.mark.slow] if template.__name__ in SCANNED else []
        if template.__name__ in SCANNED and not has_tesseract():
            marks.append(pytest.mark.skip(reason="tesseract não instalado"))
        cases.append(pytest.param(template, id=template.__name__, marks=marks))
    return cases


@pytest.mark.parametrize("template", _cases())
def test_dev_layout_is_read_exactly(
    template: Callable[[int], tuple[bytes, Any]], tmp_path: Path, settings: Settings
) -> None:
    pdf_bytes, doc = template(1)
    pdf = tmp_path / f"{doc.doc_id}.pdf"
    pdf.write_bytes(pdf_bytes)
    gt = {
        "doc_id": doc.doc_id,
        "split": doc.split,
        "doc_type": doc.doc_type,
        "complexity": doc.complexity,
        "items": [vars(i) for i in doc.items],
    }
    score = evaluate.score_document(gt, evaluate.run_new(pdf))
    assert (score.matched, score.spurious, score.wrong_values) == (score.gt, 0, 0), score.misses[:5]
