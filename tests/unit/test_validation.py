# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
from pdf_intelligence.core.config import Settings
from pdf_intelligence.core.contract import IssueCode, ValidationStatus
from pdf_intelligence.extraction.rows import Cell
from pdf_intelligence.validation.rules import validate
from tests.unit.test_interpretation import drafts, raw


def _codes(item):
    return {i.code for i in item.issues}


def test_outlier_in_the_same_printed_line(settings: Settings) -> None:
    prices = ["12.950,00", "1.389,00", "15.210,00", "16.240,00"]
    rows = [raw(2, "g", p, "SOF-02", "Sofá", (f"Grade {i}",)) for i, p in enumerate(prices)]
    items = validate(drafts(rows, settings), settings.validation)
    assert IssueCode.PRICE_OUTLIER in _codes(items[1])
    assert items[1].validation_status is ValidationStatus.NEEDS_REVIEW
    assert all(i.validation_status is ValidationStatus.VALID for i in items if i is not items[1])


def test_different_products_are_not_compared(settings: Settings) -> None:
    rows = [
        raw(2, "g", "1.240,00", "SEI-01", "Pufe", top=100),
        raw(2, "g", "17.480,00", "SOF-03", "Sofá", top=120),
        raw(2, "g", "980,00", "SEI-02", "Pufe", top=140),
    ]
    assert all(
        i.validation_status is ValidationStatus.VALID
        for i in validate(drafts(rows, settings), settings.validation)
    )


def test_low_ocr_confidence(settings: Settings) -> None:
    row = raw(5, "g", "7.350,00", "JUC-01", "Poltrona")
    row = type(row)(**{**row.__dict__, "price": Cell("7.350,00", (0, 0, 1, 1), 0.1)})
    item = validate(drafts([row], settings), settings.validation)[0]
    assert IssueCode.LOW_OCR_CONFIDENCE in _codes(item)


def test_duplicates_with_different_prices(settings: Settings) -> None:
    rows = [raw(1, "g", "1,00", "A-1", "Sofá", top=100), raw(1, "g", "2,00", "A-1", "Sofá", top=120)]
    items = validate(drafts(rows, settings), settings.validation)
    assert all(IssueCode.DUPLICATE_ITEM in _codes(i) for i in items)
    assert sum(1 for i in items[0].issues if i.code is IssueCode.DUPLICATE_ITEM) == 1


def test_price_without_cents_needs_review(settings: Settings) -> None:
    item = validate(drafts([raw(1, "g", "R$ 2.350", "Q-1", "Mesa")], settings), settings.validation)[0]
    assert item.validation_status is ValidationStatus.NEEDS_REVIEW


def test_price_without_product_needs_review(settings: Settings) -> None:
    item = validate(drafts([raw(1, "g", "2.350,00")], settings), settings.validation)[0]
    assert IssueCode.UNASSIGNED_VALUE in _codes(item)
