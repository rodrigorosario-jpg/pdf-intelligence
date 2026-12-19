"""A amostra real do case: os 105 itens têm de sair exatamente como no gabarito conferido à mão."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal

import pytest

from pdf_intelligence.core.config import Settings
from pdf_intelligence.core.contract import ExtractionResult, Origin, ValidationStatus
from pdf_intelligence.pipeline import build_pipeline
from tests.conftest import REAL_GT, REAL_PDF, needs_tesseract

pytestmark = [needs_tesseract, pytest.mark.slow]


def _key(
    code: str | None, name: str | None, variation: list[str], valid_from: str | None
) -> tuple[object, ...]:
    return code, name, tuple(variation), valid_from


@pytest.fixture(scope="module")
def result(settings: Settings) -> ExtractionResult:
    return build_pipeline(settings, use_llm=False).process(REAL_PDF)


def test_every_item_matches_the_ground_truth(result: ExtractionResult) -> None:
    gt = json.loads(REAL_GT.read_text(encoding="utf-8"))["items"]
    expected = {
        _key(g["product_code"], g["product_name"], g["variation"], g["valid_from"]): (
            g["price"],
            g["availability"],
            g["valid_until"],
        )
        for g in gt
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


def test_traps_go_to_review(result: ExtractionResult) -> None:
    review = {
        (i.product_code.value, i.variation_label)
        for i in result.items
        if i.validation_status is ValidationStatus.NEEDS_REVIEW
    }
    assert ("JAT-02", "3 lugares · Grade 2") in review  # 1.389,00 no meio de preços de 13 a 16 mil
    assert ("CAM-01", "Única · Couro") in review  # corrigido pela errata
    assert ("QUA-45", "Travertino") in review  # "2.350" sem centavos


def test_correction_keeps_the_printed_value(result: ExtractionResult) -> None:
    couro = next(
        i for i in result.items if i.product_code.value == "CAM-01" and i.variation_label.endswith("Couro")
    )
    assert couro.price.value == Decimal("7940.00")
    assert couro.price.raw == "7.490,00" and couro.price.origin is Origin.INFERRED


def test_metadata_and_traceability(result: ExtractionResult) -> None:
    doc = result.document
    assert doc.table_number.value == "27" and doc.effective_date.value == date(2027, 1, 4)
    assert doc.supplier.value == "Oficina Modelo Móveis"
    assert len(doc.conditions) == 7
    assert [p.kind.value for p in result.pages] == ["native_text"] * 4 + ["scanned"]
    for item in result.items:
        assert item.price.source is not None and item.price.source.page >= 1
        assert item.price.raw


def test_nothing_left_unresolved(result: ExtractionResult) -> None:
    assert result.unresolved == [] and result.issues == []
