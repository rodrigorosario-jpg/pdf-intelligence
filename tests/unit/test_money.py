# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
from decimal import Decimal

import pytest

from pdf_intelligence.core.contract import Availability, IssueCode
from pdf_intelligence.normalization.money import NumberLocale, detect_locale, looks_like_money, parse_price

ON_REQUEST = ("sob consulta",)
UNAVAILABLE = ("—", "-", "n/d")
PT, EN = NumberLocale.PT_BR, NumberLocale.EN_US


def parse(text: str, locale: NumberLocale = PT):
    return parse_price(text, locale, ON_REQUEST, UNAVAILABLE)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("12.950,00", "12950.00"),
        ("R$ 1.200,00", "1200.00"),
        ("R$1.200,00", "1200.00"),
        ("1000,00", "1000.00"),
        ("1 000,00", "1000.00"),
        ("9,90", "9.90"),
        ("1.234.567,89", "1234567.89"),
        ("1.200,-", "1200.00"),
    ],
)
def test_brazilian_formats(text: str, expected: str) -> None:
    result = parse(text)
    assert result.value == Decimal(expected)
    assert result.availability is Availability.PRICED
    assert result.issues == ()


@pytest.mark.parametrize(
    ("text", "expected"), [("1,234.56", "1234.56"), ("US$ 16,380.00", "16380.00"), ("12.50", "12.50")]
)
def test_english_formats(text: str, expected: str) -> None:
    assert parse(text, EN).value == Decimal(expected)
    assert parse(text, EN).issues == ()


def test_dot_cents_is_ambiguous_in_brazilian_document() -> None:
    result = parse("12.50", PT)
    assert result.value == Decimal("12.50")
    assert IssueCode.PRICE_AMBIGUOUS_FORMAT in result.issues


def test_thousands_without_cents_is_read_and_flagged() -> None:
    result = parse("R$ 2.350")
    assert result.value == Decimal("2350.00")
    assert IssueCode.PRICE_WITHOUT_CENTS in result.issues


@pytest.mark.parametrize("text", ["sob consulta", "Sob Consulta"])
def test_on_request(text: str) -> None:
    assert parse(text).availability is Availability.ON_REQUEST
    assert parse(text).value is None


@pytest.mark.parametrize("text", ["—", "-", "N/D"])
def test_unavailable(text: str) -> None:
    assert parse(text).availability is Availability.UNAVAILABLE


@pytest.mark.parametrize("text", ["abc", "12,3", "R$"])
def test_unreadable_is_never_a_number(text: str) -> None:
    result = parse(text)
    assert result.value is None
    assert result.availability is Availability.UNREADABLE


@pytest.mark.parametrize("text", ["10234", "2", "45", "2027", "04/01/2027", "Grade 1"])
def test_plain_integers_and_dates_are_not_money(text: str) -> None:
    assert not looks_like_money(text)


def test_detect_locale() -> None:
    assert detect_locale(["1,234.56", "16,380.00", "12.50"]) is EN
    assert detect_locale(["12.950,00", "1.200,00"]) is PT
    assert detect_locale([]) is PT
