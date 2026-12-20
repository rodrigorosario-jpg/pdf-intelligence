# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest
from openpyxl import load_workbook

from pdf_intelligence.main import EXIT_EMPTY, EXIT_FAILED, EXIT_OK, main
from tests.conftest import PdfMaker

TABLE = [
    (40, 100, "Código", "Helvetica-Bold", 9),
    (100, 100, "Produto", "Helvetica-Bold", 9),
    (300, 100, "Preço", "Helvetica-Bold", 9),
    (40, 120, "SOF-01", "Helvetica", 9),
    (100, 120, "Sofá Teste", "Helvetica", 9),
    (300, 120, "1.234,00", "Helvetica", 9),
    (40, 135, "SOF-02", "Helvetica", 9),
    (100, 135, '=HYPERLINK("http://x")', "Helvetica", 9),
    (300, 135, "2.345,00", "Helvetica", 9),
]


def test_extract_writes_json_and_spreadsheet(make_pdf: PdfMaker, tmp_path: Path) -> None:
    pdf = make_pdf([TABLE], name="tabela.pdf")
    out = tmp_path / "out"
    assert main(["extrair", str(pdf), "--saida", str(out), "--log", "ERROR"]) == EXIT_OK
    data = json.loads((out / "tabela.json").read_text(encoding="utf-8"))
    assert data["contract_version"] and len(data["items"]) == 2
    wb = load_workbook(out / "tabela.xlsx")
    assert wb.sheetnames == ["Itens", "Conferência", "Pendências", "Documento"]
    items = wb["Itens"]
    header = [c.value for c in items[1]]
    assert header[:4] == ["Código", "Produto", "Variação", "Preço (R$)"] and len(header) == 8
    assert items["D2"].value == 1234.0
    assert items["D2"].number_format == "#,##0.00"


def test_spreadsheet_never_contains_formulas(make_pdf: PdfMaker, tmp_path: Path) -> None:
    """Texto do PDF começando com '=' não pode virar fórmula (injeção de fórmula)."""
    pdf = make_pdf([TABLE], name="tabela.pdf")
    main(["extrair", str(pdf), "--saida", str(tmp_path), "--log", "ERROR"])
    with zipfile.ZipFile(tmp_path / "tabela.xlsx") as z:
        sheets = [z.read(n).decode() for n in z.namelist() if n.startswith("xl/worksheets/")]
    assert all("<f>" not in s for s in sheets)
    names = [c.value for c in load_workbook(tmp_path / "tabela.xlsx")["Itens"]["B"]]
    assert '=HYPERLINK("http://x")' in names


def test_document_without_items_exits_with_code_3(make_pdf: PdfMaker, tmp_path: Path) -> None:
    pdf = make_pdf([[(40, 100, "Só texto, sem preço nenhum", "Helvetica", 10)]], name="vazio.pdf")
    assert main(["extrair", str(pdf), "--saida", str(tmp_path), "--log", "ERROR"]) == EXIT_EMPTY


def test_invalid_file_exits_with_code_1(tmp_path: Path) -> None:
    fake = tmp_path / "falso.pdf"
    fake.write_text("não sou um pdf", encoding="utf-8")
    assert main(["extrair", str(fake), "--saida", str(tmp_path), "--log", "ERROR"]) == EXIT_FAILED


@pytest.mark.parametrize("isolate", [False, True])
def test_batch_continues_after_a_bad_file(make_pdf: PdfMaker, tmp_path: Path, isolate: bool) -> None:
    folder = tmp_path / "entrada"
    folder.mkdir()
    make_pdf([TABLE], name="entrada/boa.pdf")
    (folder / "ruim.pdf").write_bytes(b"%PDF-1.4\n lixo sem estrutura")
    out = tmp_path / "out"
    args = ["lote", str(folder), "--saida", str(out), "--log", "ERROR"] + (["--isolar"] if isolate else [])
    assert main(args) == EXIT_FAILED
    assert (out / "boa.json").exists()
    failures = json.loads((out / "falhas.json").read_text(encoding="utf-8"))
    assert [f["file_name"] for f in failures] == ["ruim.pdf"]


def test_schema_command(tmp_path: Path) -> None:
    target = tmp_path / "schema.json"
    assert main(["esquema", "--saida", str(target)]) == EXIT_OK
    assert json.loads(target.read_text(encoding="utf-8"))["title"] == "ExtractionResult"
