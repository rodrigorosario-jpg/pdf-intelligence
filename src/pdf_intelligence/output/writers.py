# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Saídas: JSON (contrato completo) e planilha para a conferência humana.

Segurança da planilha: texto vindo do PDF nunca vira fórmula. Toda célula de texto é
gravada como texto puro (tipo "s"), então um "=HYPERLINK(...)" no PDF aparece como texto.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from ..core.contract import ExtractionResult, Issue, PriceItem, Severity, ValidationStatus

FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
HEADER_FILL = PatternFill("solid", fgColor="1F2937")
REVIEW_FILL = PatternFill("solid", fgColor="FDE68A")
MAX_COLUMN_WIDTH = 60

ITEM_COLUMNS = [
    "Código",
    "Produto",
    "Variação",
    "Medidas",
    "Preço",
    "Disponibilidade",
    "Válido de",
    "Válido até",
    "Status",
    "Alertas",
    "Página",
    "Origem do preço",
    "Texto impresso",
    "ID",
]
AVAILABILITY_PT = {
    "priced": "Com preço",
    "on_request": "Sob consulta",
    "unavailable": "Indisponível",
    "unreadable": "Ilegível",
}
STATUS_PT = {ValidationStatus.VALID: "OK", ValidationStatus.NEEDS_REVIEW: "Conferir"}


def write_json(result: ExtractionResult, path: Path) -> None:
    path.write_text(result.model_dump_json(indent=2), encoding="utf-8")


def _alerts(issues: Iterable[Issue]) -> str:
    return " | ".join(i.message for i in issues if i.severity is not Severity.INFO)


def _item_row(item: PriceItem) -> list[Any]:
    return [
        item.product_code.value,
        item.product_name.value,
        item.variation_label,
        item.dimensions.value,
        float(item.price.value) if item.price.value is not None else None,
        AVAILABILITY_PT[item.availability.value],
        item.valid_from.value,
        item.valid_until.value,
        STATUS_PT[item.validation_status],
        _alerts(item.issues),
        item.price.source.page if item.price.source else None,
        item.price.origin.value,
        item.price.raw,
        item.item_id,
    ]


def _put(ws: Worksheet, row: int, values: list[Any]) -> None:
    for col, value in enumerate(values, start=1):
        cell = ws.cell(row=row, column=col, value=value)
        if isinstance(value, str):
            cell.data_type = "s"  # nunca fórmula, mesmo que comece com "="


def _sheet(
    wb: Workbook, title: str, header: list[str], rows: Iterable[list[Any]], first: bool = False
) -> Worksheet:
    ws = wb.active if first and wb.active is not None else wb.create_sheet()
    ws.title = title
    _put(ws, 1, header)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = HEADER_FILL
    for index, values in enumerate(rows, start=2):
        _put(ws, index, values)
    for col in range(1, len(header) + 1):
        letter = get_column_letter(col)
        width = max((len(str(c.value)) for c in ws[letter] if c.value is not None), default=8)
        ws.column_dimensions[letter].width = min(MAX_COLUMN_WIDTH, width + 2)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    return ws


def write_xlsx(result: ExtractionResult, path: Path) -> None:
    wb = Workbook()
    items = _sheet(wb, "Itens", ITEM_COLUMNS, (_item_row(i) for i in result.items), first=True)
    price_col = ITEM_COLUMNS.index("Preço") + 1
    for row in range(2, items.max_row + 1):
        items.cell(row=row, column=price_col).number_format = "#,##0.00"
        if (
            items.cell(row=row, column=ITEM_COLUMNS.index("Status") + 1).value
            == STATUS_PT[ValidationStatus.NEEDS_REVIEW]
        ):
            for cell in items[row]:
                cell.fill = REVIEW_FILL
    review = [i for i in result.items if i.validation_status is ValidationStatus.NEEDS_REVIEW]
    _sheet(
        wb,
        "Conferência",
        ["ID", "Produto", "Variação", "Preço lido", "Texto impresso", "Motivos", "Página", "Evidência"],
        (
            [
                i.item_id,
                i.product_name.value,
                i.variation_label,
                float(i.price.value) if i.price.value is not None else None,
                i.price.raw,
                _alerts(i.issues),
                i.price.source.page if i.price.source else None,
                i.price.source.evidence if i.price.source else None,
            ]
            for i in review
        ),
    )
    pending = [["Valor sem item", u.page, u.text, u.reason] for u in result.unresolved]
    pending += [[i.code.value, i.page, i.message, i.severity.value] for i in result.issues]
    _sheet(wb, "Pendências", ["Tipo", "Página", "Texto", "Detalhe"], pending)
    doc = result.document
    _sheet(
        wb,
        "Documento",
        ["Campo", "Valor"],
        [
            ["Arquivo", doc.file_name],
            ["SHA-256", doc.sha256],
            ["Páginas", doc.page_count],
            ["Fornecedor", doc.supplier.value],
            ["Tabela nº", doc.table_number.value],
            ["Vigência a partir de", doc.effective_date.value],
            ["Itens", result.metrics.items],
            ["Itens OK", result.metrics.valid],
            ["Itens para conferir", result.metrics.needs_review],
            ["Valores sem item", result.metrics.unresolved_values],
            ["Versão do contrato", result.contract_version],
            ["Execução", result.run_id],
            ["Gerado em", result.generated_at.isoformat(timespec="seconds")],
            *[["Condição", c] for c in doc.conditions],
            *[["Nota", n] for n in doc.notes],
        ],
    )
    wb.save(path)


def json_schema() -> dict[str, Any]:
    schema: dict[str, Any] = ExtractionResult.model_json_schema()
    return schema


def write_schema(path: Path) -> None:
    path.write_text(json.dumps(json_schema(), ensure_ascii=False, indent=2), encoding="utf-8")
