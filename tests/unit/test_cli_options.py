# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Opções de IA na linha de comando, arquivo .env e relatório de comparação."""

from __future__ import annotations

from pathlib import Path

import pytest

from pdf_intelligence.core.config import LlmMode, LlmProvider, Settings, load_env_file
from pdf_intelligence.core.contract import IssueCode
from pdf_intelligence.extraction.layout_reader import LayoutReader
from pdf_intelligence.extraction.rows import Attribute, Cell, PageExtraction, RawRow
from pdf_intelligence.main import _parser, _with_llm
from pdf_intelligence.output.report import compare_report
from pdf_intelligence.pipeline import Pipeline
from tests.conftest import PdfMaker


@pytest.mark.parametrize(
    ("argv", "expected"),
    [
        (["extrair", "x.pdf"], None),
        (["extrair", "x.pdf", "--ia"], ""),
        (["extrair", "x.pdf", "--ia", "gemini"], "gemini"),
        (["comparar", "x.pdf", "--ia", "claude"], "claude"),
    ],
)
def test_ia_option(argv: list[str], expected: str | None) -> None:
    assert _parser().parse_args(argv).ia == expected


def test_unknown_provider_is_refused(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        _parser().parse_args(["extrair", "x.pdf", "--ia", "outro"])
    assert "claude ou gemini" in capsys.readouterr().err


def test_with_llm_overrides_only_what_was_asked(settings: Settings) -> None:
    assert _with_llm(settings, None) is settings
    gemini = _with_llm(settings, "gemini")
    assert gemini.llm.enabled and gemini.llm.provider is LlmProvider.GEMINI
    assert gemini.llm.mode is settings.llm.mode
    default = _with_llm(settings, "", LlmMode.ALWAYS)
    assert default.llm.provider is settings.llm.provider and default.llm.mode is LlmMode.ALWAYS


def test_env_file_does_not_override_and_returns_only_names(tmp_path: Path) -> None:
    env = tmp_path / ".env"
    env.write_text(
        "# comentário\nGEMINI_API_KEY='segredo'\nexport OUTRA=1\nVAZIA=\nJA_EXISTE=novo\nsem_igual\n",
        encoding="utf-8",
    )
    environ = {"JA_EXISTE": "antigo"}
    loaded = load_env_file(env, environ)
    assert loaded == ["GEMINI_API_KEY", "OUTRA"]
    assert environ == {"JA_EXISTE": "antigo", "GEMINI_API_KEY": "segredo", "OUTRA": "1"}
    assert load_env_file(tmp_path / "nao_existe", environ) == []


class _FixedReader:
    """Leitura por 'IA' que concorda num item, diverge noutro e acha um a mais."""

    name = "llm:teste"

    def read(self, pdf_path: Path, page_number: int) -> PageExtraction:
        def row(name: str, price: str) -> RawRow:
            return RawRow(
                page=page_number,
                extractor=self.name,
                group_id="g",
                price=Cell(price),
                product=Cell(name),
                attributes=(Attribute("Coluna", Cell("Preço")),) if name == "Mesa Ipê" else (),
            )

        page = PageExtraction(page=page_number, extractor=self.name)
        page.rows += [row("Mesa Ipê", "1.200,00"), row("Cadeira Ipê", "540,00"), row("Banco Ipê", "300,00")]
        return page


def test_compare_report_counts_each_case(settings: Settings, make_pdf: PdfMaker) -> None:
    llm = settings.llm.model_copy(update={"enabled": True, "mode": LlmMode.ALWAYS})
    pipeline = Pipeline(
        settings.model_copy(update={"llm": llm}), LayoutReader(settings.vocabulary), None, _FixedReader()
    )
    pdf = make_pdf(
        [
            [
                (40, 80, "Produto", "Helvetica-Bold", 10),
                (300, 80, "Preço", "Helvetica-Bold", 10),
                (40, 100, "Mesa Ipê", "Helvetica", 10),
                (300, 100, "1.200,00", "Helvetica", 10),
                (40, 115, "Cadeira Ipê", "Helvetica", 10),
                (300, 115, "450,00", "Helvetica", 10),
            ]
        ]
    )
    result = pipeline.process(pdf)
    codes = [i.code for item in result.items for i in item.issues]
    assert IssueCode.EXTRACTORS_DISAGREE in codes and IssueCode.SINGLE_EXTRACTOR_ONLY in codes
    report = compare_report(result, "teste", 1.0)
    page_line = next(line for line in report.splitlines() if line.strip().startswith("1 |"))
    assert [c.strip() for c in page_line.split("|")] == ["1", "1", "1", "0", "1", "ok"]
    assert "Leituras divergem" in report and "450,00" in report and "540,00" in report
