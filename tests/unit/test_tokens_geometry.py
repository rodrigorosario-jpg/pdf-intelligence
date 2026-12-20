# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
import pytest

from pdf_intelligence.extraction.geometry import Chunk, Line, Word, build_lines, transpose
from pdf_intelligence.extraction.tokens import Availability, is_code, is_dimensions, refine, refine_line
from tests.conftest import word


@pytest.mark.parametrize("text", ["SOF-01", "ACÁ-39", "BAS-180", "10234", "A1"])
def test_codes(text: str) -> None:
    assert is_code(text)


@pytest.mark.parametrize("text", ["Sofá", "2", "Grade", "ABC", "sofa-1"])
def test_not_codes(text: str) -> None:
    assert not is_code(text)


@pytest.mark.parametrize("text", ["180 × 95 × 80", "Ø 45 × 55 cm", "90x60"])
def test_dimensions(text: str) -> None:
    assert is_dimensions(text)


def test_build_lines_splits_cells_by_gap() -> None:
    words = [word("Sofá", 10, 100), word("Aurora", 37, 100), word("9.870,00", 300, 101)]
    lines = build_lines(words)
    assert len(lines) == 1
    assert [c.text for c in lines[0].chunks] == ["Sofá Aurora", "9.870,00"]


def test_leader_dots_separate_label_and_price() -> None:
    words = [
        word("Carvalho", 10, 100),
        word("..........", 45, 100),
        word("R$", 110, 100),
        word("6.850,00", 124, 100),
    ]
    line = build_lines(words)[0]
    assert [c.text for c in line.chunks] == ["Carvalho", "R$ 6.850,00"]


def test_refine_splits_value_glued_to_text(availability: Availability) -> None:
    chunk = Chunk((word("Terracota", 0, 0), word("R$", 60, 0), word("2.350", 75, 0)))
    assert [c.text for c in refine(chunk, availability)] == ["Terracota", "R$ 2.350"]


def test_refine_strips_trailing_period(availability: Availability) -> None:
    line = refine_line(Line((Chunk((word("4.250,00.", 0, 0),)),)), availability)
    assert line.chunks[0].text == "4.250,00"


def test_refine_splits_trailing_on_request(availability: Availability) -> None:
    chunk = Chunk((word("Laca", 0, 0), word("sob", 30, 0), word("consulta", 50, 0)))
    assert [c.text for c in refine(chunk, availability)] == ["Laca", "sob consulta"]


@pytest.mark.parametrize("rotation", [90, 180, 270])
def test_transpose_keeps_size(rotation: int) -> None:
    w = Word("x", 10, 30, 100, 110, 10)
    t = transpose(w, 595, 842, rotation)
    assert {round(t.x1 - t.x0), round(t.bottom - t.top)} == {20, 10}


def test_transpose_90_reads_top_as_x() -> None:
    t = transpose(Word("x", 700, 710, 40, 60, 10), 842, 595, 90)
    assert (t.x0, t.top) == (40, 842 - 710)
