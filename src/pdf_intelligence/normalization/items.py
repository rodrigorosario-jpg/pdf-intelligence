# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Converte linhas lidas (já com identidade resolvida) em itens do contrato."""

from __future__ import annotations

import re
from decimal import Decimal

from ..core.config import Vocabulary
from ..core.contract import (
    Availability,
    FieldValue,
    Issue,
    IssueCode,
    Origin,
    PriceItem,
    Severity,
    Source,
    ValidationStatus,
    VariationAttribute,
)
from ..extraction.rows import Cell, RawRow
from ..interpretation.identity import ResolvedRow
from .money import NumberLocale, parse_price
from .text import clean

ISSUE_TEXT = {
    IssueCode.PRICE_AMBIGUOUS_FORMAT: "Formato do preço ambíguo (ponto pode ser milhar ou centavos)",
    IssueCode.PRICE_WITHOUT_CENTS: "Preço impresso sem centavos; conferir o valor",
    IssueCode.PRICE_UNREADABLE: "Havia um valor, mas não deu para ler como preço",
}
_DIMS_SPACES = re.compile(r"\s*[x×X]\s*")


def _source(cell: Cell | None, row: RawRow, evidence: str | None = None) -> Source | None:
    if cell is None:
        return None
    return Source(
        page=row.page, extractor=row.extractor, bbox=cell.bbox, evidence=(evidence or cell.text)[:200]
    )


def text_field(cell: Cell | None, row: RawRow, inherited: bool = False) -> FieldValue[str]:
    if cell is None or not clean(cell.text):
        return FieldValue[str].not_found()
    return FieldValue[str](
        value=clean(cell.text),
        raw=cell.text,
        origin=Origin.INFERRED if inherited else Origin.EXTRACTED,
        confidence=cell.confidence,
        source=_source(cell, row),
    )


def _dimensions(cell: Cell | None, row: RawRow) -> FieldValue[str]:
    if cell is None:
        return FieldValue[str].not_found()
    value = _DIMS_SPACES.sub(" × ", clean(cell.text)).removesuffix("cm").strip()
    return FieldValue[str](
        value=value,
        raw=cell.text,
        origin=Origin.NORMALIZED,
        confidence=cell.confidence,
        source=_source(cell, row),
    )


def _variation(row: RawRow) -> list[VariationAttribute]:
    out = []
    for attr in row.attributes:
        value = clean(attr.value.text)
        if not value:
            continue
        out.append(
            VariationAttribute(
                name=clean(attr.name),
                value=FieldValue[str](
                    value=value,
                    raw=attr.value.text,
                    origin=Origin.EXTRACTED,
                    confidence=attr.value.confidence,
                    source=_source(attr.value, row),
                ),
            )
        )
    return out


def price_field(
    cell: Cell, row: RawRow, locale: NumberLocale, vocab: Vocabulary, evidence: str
) -> tuple[FieldValue[Decimal], Availability, list[Issue]]:
    parsed = parse_price(
        cell.text, locale, vocab.availability["on_request"], vocab.availability["unavailable"]
    )
    origin = Origin.NORMALIZED if parsed.value is not None else Origin.NOT_FOUND
    field = FieldValue[Decimal](
        value=parsed.value,
        raw=cell.text,
        origin=origin,
        confidence=cell.confidence,
        source=_source(cell, row, evidence),
    )
    issues = [
        Issue(code=code, severity=Severity.WARNING, message=ISSUE_TEXT[code], page=row.page)
        for code in parsed.issues
    ]
    return field, parsed.availability, issues


def build_item(item_id: str, resolved: ResolvedRow, locale: NumberLocale, vocab: Vocabulary) -> PriceItem:
    row = resolved.row
    variation = _variation(row)
    label = " · ".join(v.value.value or "" for v in variation)
    product = text_field(resolved.product, row, resolved.product_inherited)
    evidence = " | ".join(x for x in (product.value, label, row.price.text) if x)
    price, availability, issues = price_field(row.price, row, locale, vocab, evidence)
    issues.extend(row.issues)
    if resolved.product_inherited:
        issues.append(
            Issue(
                code=IssueCode.INHERITED_PRODUCT,
                severity=Severity.INFO,
                page=row.page,
                message=f"Nome do produto herdado da linha anterior (página {resolved.inherited_from_page})",
            )
        )
    return PriceItem(
        item_id=item_id,
        product_code=text_field(resolved.code, row, resolved.code_inherited),
        product_name=product,
        product_description=text_field(row.description, row),
        variation=variation,
        variation_label=label,
        dimensions=_dimensions(row.dimensions, row),
        price=price,
        availability=availability,
        valid_from=FieldValue.not_found(),
        valid_until=FieldValue.not_found(),
        validation_status=ValidationStatus.VALID,
        issues=issues,
    )
