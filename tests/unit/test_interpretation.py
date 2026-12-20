# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
from datetime import date
from decimal import Decimal

from pdf_intelligence.core.config import Settings
from pdf_intelligence.core.contract import IssueCode, Origin, Severity
from pdf_intelligence.extraction.rows import Attribute, Cell, RawRow
from pdf_intelligence.interpretation.adjustments import Draft, apply_corrections, apply_footnotes
from pdf_intelligence.interpretation.identity import resolve_identity
from pdf_intelligence.interpretation.metadata import PageText, extract_metadata
from pdf_intelligence.normalization.items import build_item
from pdf_intelligence.normalization.money import NumberLocale

PT = NumberLocale.PT_BR


def raw(
    page: int,
    group: str,
    price: str,
    code: str | None = None,
    product: str | None = None,
    variation: tuple[str, ...] = (),
    top: float = 100,
    **kw: object,
) -> RawRow:
    return RawRow(
        page=page,
        extractor="layout",
        group_id=group,
        price=Cell(price, (300, top, 340, top + 10)),
        code=Cell(code) if code else None,
        product=Cell(product) if product else None,
        attributes=tuple(Attribute(f"A{i}", Cell(v)) for i, v in enumerate(variation)),
        **kw,
    )


def drafts(rows: list[RawRow], settings: Settings) -> list[Draft]:
    return [
        Draft(build_item(f"i{n}", r, PT, settings.vocabulary), r.row)
        for n, r in enumerate(resolve_identity(rows))
    ]


def test_product_name_is_inherited_inside_group() -> None:
    rows = [raw(1, "g", "1,00", "A-1", "Sofá"), raw(1, "g", "2,00", "A-2")]
    resolved = resolve_identity(rows)
    assert resolved[1].product.text == "Sofá" and resolved[1].product_inherited
    assert resolved[1].code.text == "A-2" and not resolved[1].code_inherited


def test_inheritance_crosses_page_only_for_same_table() -> None:
    same = [
        raw(1, "p1", "1,00", "A-1", "Sofá", price_column="Grade 1"),
        raw(2, "p2", "2,00", "A-2", price_column="Grade 1"),
    ]
    other = [
        raw(1, "p1", "1,00", "A-1", "Sofá", price_column="Grade 1"),
        raw(2, "p2", "2,00", "A-2", price_column="Preço"),
    ]
    assert resolve_identity(same)[1].product.text == "Sofá"
    assert resolve_identity(other)[1].product is None  # tabela diferente: não herda; nada é inventado


def test_inherited_name_is_marked_inferred(settings: Settings) -> None:
    items = drafts([raw(1, "g", "1,00", "A-1", "Sofá"), raw(1, "g", "2,00", "A-2")], settings)
    assert items[1].item.product_name.origin is Origin.INFERRED
    assert any(
        i.code is IssueCode.INHERITED_PRODUCT and i.severity is Severity.INFO for i in items[1].item.issues
    )


def test_promotion_footnote_with_struck_price_creates_full_price_item(settings: Settings) -> None:
    row = raw(
        4,
        "g",
        "R$ 1.390,00",
        "BNQ-65",
        "Banqueta",
        ("Carvalho",),
        footnote_marker="*",
        struck_price=Cell("R$ 1.650,00"),
    )
    out = apply_footnotes(
        drafts([row], settings),
        {4: {"*": "Promoção válida para pedidos até 31/01/2027."}},
        PT,
        settings.vocabulary,
    )
    assert len(out) == 2
    promo, full = out[0].item, out[1].item
    assert promo.valid_until.value == date(2027, 1, 31)
    assert full.price.value == Decimal("1650.00") and full.valid_from.value == date(2027, 2, 1)
    assert full.price.origin is Origin.INFERRED


def test_struck_price_without_note_goes_to_review(settings: Settings) -> None:
    row = raw(1, "g", "R$ 1.390,00", "BNQ-65", "Banqueta", struck_price=Cell("R$ 1.650,00"))
    out = apply_footnotes(drafts([row], settings), {}, PT, settings.vocabulary)
    assert any(i.severity is Severity.WARNING for i in out[0].item.issues)


def test_price_correction_applies_to_the_cited_variation(settings: Settings) -> None:
    rows = [
        raw(2, "g", "4.290,00", "POL-01", "Poltrona", ("Grade 1",)),
        raw(2, "g", "7.490,00", "POL-01", "Poltrona", ("Couro",)),
    ]
    out, report = apply_corrections(
        drafts(rows, settings), [(4, Cell("Poltrona (POL-01), couro: R$ 7.940,00."))], PT, settings.vocabulary
    )
    assert report.issues == []
    couro = out[1].item
    assert couro.price.value == Decimal("7940.00") and couro.price.raw == "7.490,00"
    assert couro.price.origin is Origin.INFERRED
    assert any(
        i.code is IssueCode.CORRECTION_APPLIED and i.severity is Severity.WARNING for i in couro.issues
    )
    assert out[0].item.price.value == Decimal("4290.00")


def test_ambiguous_correction_is_not_applied(settings: Settings) -> None:
    rows = [
        raw(2, "g", "4.290,00", "POL-01", "Poltrona", ("Grade 1",)),
        raw(2, "g", "7.490,00", "POL-01", "Poltrona", ("Couro",)),
    ]
    out, report = apply_corrections(
        drafts(rows, settings), [(4, Cell("Poltrona (POL-01): R$ 7.940,00."))], PT, settings.vocabulary
    )
    assert [i.code for i in report.issues] == [IssueCode.CORRECTION_NOT_MATCHED]
    assert [d.item.price.value for d in out] == [Decimal("4290.00"), Decimal("7490.00")]


def test_discontinued_sets_valid_until(settings: Settings) -> None:
    rows = [
        raw(4, "g", "R$ 2.350", "MES-45", "Mesa", ("Terracota",)),
        raw(4, "g", "R$ 2.480,00", "MES-45", "Mesa", ("Mármore",)),
    ]
    out, _ = apply_corrections(
        drafts(rows, settings),
        [(4, Cell("Mesa em Terracota (MES-45) sai de linha em 31/03/2027."))],
        PT,
        settings.vocabulary,
    )
    assert out[0].item.valid_until.value == date(2027, 3, 31)
    assert out[1].item.valid_until.value is None


def test_metadata(settings: Settings) -> None:
    pages = [
        PageText(
            1,
            [
                "TABELA DE PREÇOS Nº 12",
                "Vigência a partir de 06/01/2027",
                "Substitui a tabela nº 11",
                "Condições gerais",
                "1. Preços sem IPI.",
                "2. Frete à parte.",
                "Grades",
            ],
            ["Fornecedor Exemplo", "TABELA DE PREÇOS Nº 12"],
        )
    ]
    meta = extract_metadata(pages, settings.vocabulary)
    assert meta.table_number.value == "12"
    assert meta.effective_date.value == date(2027, 1, 6)
    assert meta.supplier.value == "Fornecedor Exemplo"
    assert meta.conditions == ["1. Preços sem IPI.", "2. Frete à parte."]


def test_missing_metadata_is_not_found(settings: Settings) -> None:
    meta = extract_metadata([PageText(1, ["nada aqui"])], settings.vocabulary)
    assert meta.table_number.origin is Origin.NOT_FOUND and meta.effective_date.value is None
