# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Leitores de tabela, lista e página, com palavras sintéticas (sem PDF)."""

from pdf_intelligence.core.config import Settings
from pdf_intelligence.extraction.geometry import build_lines
from pdf_intelligence.extraction.layout_reader import LayoutReader
from pdf_intelligence.extraction.regions import split_regions
from pdf_intelligence.extraction.tokens import Availability, refine_line
from tests.conftest import row, word


def _attrs(r):
    return [(a.name, a.value.text) for a in r.attributes]


def test_table_with_header_and_several_price_columns(settings: Settings) -> None:
    words = (
        row(100, (40, "Código"), (100, "Produto"), (220, "Grade 1"), (300, "Grade 2"))
        + row(120, (40, "SOF-01"), (100, "Sofá Aurora"), (220, "9.870,00"), (300, "10.540,00"))
        + row(135, (40, "SOF-02"), (220, "12.950,00"), (300, "—"))
    )
    page = LayoutReader(settings.vocabulary).read(words, 1)
    assert len(page.rows) == 4
    first = page.rows[0]
    assert (first.code.text, first.product.text, first.price.text) == ("SOF-01", "Sofá Aurora", "9.870,00")
    assert ("Coluna de preço", "Grade 1") in _attrs(first)
    assert page.rows[2].product is None  # o nome é herdado depois, na interpretação
    assert page.rows[3].price.text == "—"


def test_numeric_columns_that_are_not_price_are_ignored(settings: Settings) -> None:
    words = (
        row(100, (40, "Código"), (100, "Produto"), (220, "IPI %"), (280, "Qtd."), (330, "Preço"))
        + row(120, (40, "TAL-18"), (100, "Mesa Tália"), (220, "5,00"), (280, "1"), (330, "16.380,00"))
        + row(135, (40, "TAL-19"), (100, "Mesa Lírio"), (220, "5,00"), (280, "2"), (330, "6.380,00"))
    )
    page = LayoutReader(settings.vocabulary).read(words, 1)
    assert [r.price.text for r in page.rows] == ["16.380,00", "6.380,00"]
    assert all(_attrs(r) == [] for r in page.rows)


def test_list_with_headings_groups_and_struck_price(settings: Settings) -> None:
    words = [
        word("Banqueta", 40, 100, size=12, bold=True),
        word("Cerrado", 90, 100, size=12, bold=True),
        *row(118, (40, "BNQ-65 · Assento a 65 cm")),
        word("Carvalho*", 46, 132),
        word("R$", 200, 132, struck=True),
        word("1.650,00", 215, 132, struck=True),
        word("R$", 270, 132),
        word("1.390,00", 285, 132),
        word("Preto", 46, 146),
        word("fosco", 78, 146),
        word("R$", 270, 146),
        word("1.480,00", 285, 146),
    ]
    page = LayoutReader(settings.vocabulary).read(words, 1)
    assert [r.price.text for r in page.rows] == ["R$ 1.390,00", "R$ 1.480,00"]
    promo = page.rows[0]
    assert promo.product.text == "Banqueta Cerrado" and promo.code.text == "BNQ-65"
    assert promo.struck_price.text == "R$ 1.650,00" and promo.footnote_marker == "*"
    assert ("Opção", "Carvalho") in _attrs(promo)


def test_correction_block_is_taken_out_of_the_page(settings: Settings) -> None:
    words = (
        row(100, (40, "Código"), (100, "Produto"), (300, "Preço"))
        + row(120, (40, "POL-01"), (100, "Poltrona"), (300, "7.490,00"))
        + row(122 + 30, (40, "Correções desta edição"))
        + row(167, (40, "• Poltrona (POL-01): R$ 7.940,00."))
        + row(182, (40, "• Mesa (MES-45) sai de linha em 31/03/2027."))
    )
    page = LayoutReader(settings.vocabulary).read(words, 1)
    assert len(page.rows) == 1
    # o ponto final grudado no valor é removido na leitura do valor
    assert [c.text for c in page.corrections] == [
        "Poltrona (POL-01): R$ 7.940,00",
        "Mesa (MES-45) sai de linha em 31/03/2027.",
    ]
    assert page.unresolved == []


def test_table_of_contents_line_is_not_a_correction_block(settings: Settings) -> None:
    words = row(100, (40, "Correções desta edição"), (300, "página 4")) + row(115, (40, "Lançamentos"))
    assert LayoutReader(settings.vocabulary).read(words, 1).corrections == []


def test_two_tables_side_by_side_become_two_regions(availability: Availability) -> None:
    words = []
    for i in range(4):
        top = 100 + 15 * i
        words += row(
            top,
            (40, f"A-0{i}"),
            (90, "Sofá"),
            (200, "1.000,00"),
            (300, f"B-0{i}"),
            (350, "Mesa"),
            (460, "2.000,00"),
        )
    lines = [refine_line(ln, availability) for ln in build_lines(words)]
    regions = split_regions(lines, 10, availability)
    assert len(regions.columns) == 2


def test_observation_column_does_not_split_the_table(availability: Availability) -> None:
    words = []
    for i in range(4):
        words += row(
            100 + 15 * i, (40, f"A-0{i}"), (90, "Sofá"), (200, "1.000,00"), (300, "entrega imediata")
        )
    lines = [refine_line(ln, availability) for ln in build_lines(words)]
    assert len(split_regions(lines, 10, availability).columns) == 1


def test_lone_value_in_prose_is_kept_without_product(settings: Settings) -> None:
    """Um valor solto no texto não some: vira linha sem produto, que a validação manda conferir."""
    words = row(100, (40, "Frete para outras cidades: R$ 350,00"))
    page = LayoutReader(settings.vocabulary).read(words, 1)
    assert [(r.product, r.price.text) for r in page.rows] == [(None, "R$ 350,00")]
