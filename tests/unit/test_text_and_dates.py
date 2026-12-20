# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
from datetime import date

from pdf_intelligence.normalization.dates import find_dates, first_date
from pdf_intelligence.normalization.text import clean, equals_any, fold, matches_any


def test_fold_removes_accents_and_case() -> None:
    assert fold("Preço Unitário (R$)") == "preco unitario r"


def test_clean_removes_control_chars() -> None:
    assert clean("Sofá\x00  Aurora\x07") == "Sofá Aurora"


def test_matches_any_uses_word_boundaries() -> None:
    assert matches_any("Correções desta edição", ("correcoes",))
    assert not matches_any("Grade 12", ("grade 1",))


def test_equals_any_symbols_compared_raw() -> None:
    assert equals_any("—", ("—",))
    assert not equals_any("Sofá", ("—",))  # "—" vira "" quando dobrado: não pode casar com tudo


def test_dates() -> None:
    assert first_date("vigência a partir de 04/01/2027") == date(2027, 1, 4)
    assert find_dates("31/02/2027 e 01/03/2027") == [date(2027, 3, 1)]  # data impossível é ignorada
    assert first_date("sem data") is None
