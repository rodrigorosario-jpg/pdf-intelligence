# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""A amostra real do case: os itens têm de sair exatamente como no gabarito conferido à mão.

A amostra e o gabarito não são versionados (o PDF pertence a quem enviou o case). As expectativas
ficam todas no gabarito privado, em benchmarks/datasets/privado/; sem ele, estes testes são pulados.
"""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from typing import Any

import pytest

from pdf_intelligence.core.config import Settings
from pdf_intelligence.core.contract import ExtractionResult, Origin, ValidationStatus
from pdf_intelligence.pipeline import build_pipeline
from tests.conftest import REAL_GT, REAL_PDF, needs_real_sample, needs_tesseract

pytestmark = [needs_real_sample, needs_tesseract, pytest.mark.slow]


def _key(
    code: str | None, name: str | None, variation: list[str], valid_from: str | None
) -> tuple[object, ...]:
    return code, name, tuple(variation), valid_from


@pytest.fixture(scope="module")
def gt() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(REAL_GT.read_text(encoding="utf-8"))
    return data


@pytest.fixture(scope="module")
def result(settings: Settings) -> ExtractionResult:
    return build_pipeline(settings, use_llm=False).process(REAL_PDF)


def test_every_item_matches_the_ground_truth(result: ExtractionResult, gt: dict[str, Any]) -> None:
    expected = {
        _key(g["product_code"], g["product_name"], g["variation"], g["valid_from"]): (
            g["price"],
            g["availability"],
            g["valid_until"],
        )
        for g in gt["items"]
    }
    got = {
        _key(
            i.product_code.value,
            i.product_name.value,
            [v.value.value or "" for v in i.variation],
            i.valid_from.value.isoformat() if i.valid_from.value else None,
        ): (
            str(i.price.value) if i.price.value is not None else None,
            i.availability.value,
            i.valid_until.value.isoformat() if i.valid_until.value else None,
        )
        for i in result.items
    }
    assert got == expected


def test_traps_go_to_review(result: ExtractionResult, gt: dict[str, Any]) -> None:
    review = {
        (i.product_code.value, i.product_name.value, tuple(v.value.value or "" for v in i.variation))
        for i in result.items
        if i.validation_status is ValidationStatus.NEEDS_REVIEW
    }
    traps = {
        (g["product_code"], g["product_name"], tuple(g["variation"]))
        for g in gt["items"]
        if g["expect_review"]
    }
    assert traps and traps <= review


def test_correction_keeps_the_printed_value(result: ExtractionResult, gt: dict[str, Any]) -> None:
    for fix in gt["document"]["corrections"]:
        item = next(
            i
            for i in result.items
            if i.product_code.value == fix["product_code"]
            and i.variation_label.endswith(fix["variation_suffix"])
        )
        assert item.price.value == Decimal(fix["price"])
        assert item.price.raw == fix["raw"] and item.price.origin is Origin.INFERRED


def test_metadata_and_traceability(result: ExtractionResult, gt: dict[str, Any]) -> None:
    meta, doc = gt["document"], result.document
    assert doc.table_number.value == meta["table_number"]
    assert doc.effective_date.value == date.fromisoformat(meta["effective_date"])
    assert doc.supplier.value == meta["supplier"]
    assert len(doc.conditions) == meta["conditions"]
    assert [p.kind.value for p in result.pages] == meta["page_kinds"]
    for item in result.items:
        assert item.price.source is not None and item.price.source.page >= 1
        assert item.price.raw


def test_nothing_left_unresolved(result: ExtractionResult) -> None:
    assert result.unresolved == [] and result.issues == []
