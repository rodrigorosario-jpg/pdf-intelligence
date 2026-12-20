# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Fixtures compartilhadas. Os PDFs de teste são gerados na hora (reportlab), sem binários no repositório.

A amostra real do case não é versionada: quem a tiver coloca em benchmarks/datasets/privado/
(pasta ignorada pelo Git) e os testes que dependem dela passam a rodar."""

from __future__ import annotations

import shutil
from collections.abc import Callable, Iterable
from pathlib import Path

import pytest
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from pdf_intelligence.core.config import Settings, load_settings
from pdf_intelligence.extraction.geometry import Word
from pdf_intelligence.extraction.tokens import Availability

ROOT = Path(__file__).resolve().parents[1]
PRIVATE_DIR = ROOT / "benchmarks/datasets/privado"
REAL_PDF = PRIVATE_DIR / "real_tabela_exemplo.pdf"
REAL_GT = PRIVATE_DIR / "real_tabela_exemplo.json"

# (x, y a partir do topo, texto, fonte, tamanho)
Text = tuple[float, float, str, str, float]
PdfMaker = Callable[..., Path]


def has_tesseract() -> bool:
    return shutil.which("tesseract") is not None


needs_tesseract = pytest.mark.skipif(not has_tesseract(), reason="tesseract não instalado")
needs_real_sample = pytest.mark.skipif(
    not (REAL_PDF.is_file() and REAL_GT.is_file()),
    reason="amostra real ausente (não versionada; ver benchmarks/datasets/privado)",
)


@pytest.fixture(scope="session")
def settings() -> Settings:
    return load_settings(environ={})


@pytest.fixture(scope="session")
def availability(settings: Settings) -> Availability:
    v = settings.vocabulary.availability
    return Availability(v["on_request"], v["unavailable"])


@pytest.fixture
def make_pdf(tmp_path: Path) -> PdfMaker:
    """Cria um PDF nativo com textos em posições dadas; uma lista por página."""

    def make(pages: Iterable[Iterable[Text]], name: str = "doc.pdf", **canvas_args: object) -> Path:
        path = tmp_path / name
        c = canvas.Canvas(str(path), pagesize=A4, **canvas_args)
        for page in pages:
            for x, y, text, font, size in page:
                c.setFont(font, size)
                c.drawString(x, A4[1] - y, text)
            c.showPage()
        c.save()
        return path

    return make


def word(
    text: str, x0: float, top: float, width: float | None = None, size: float = 10.0, **kw: object
) -> Word:
    """Palavra sintética: largura aproximada de 5,5 pt por caractere."""
    w = width if width is not None else 5.5 * len(text)
    return Word(text, x0, x0 + w, top, top + size, size, **kw)  # type: ignore[arg-type]


def row(top: float, *cells: tuple[float, str], size: float = 10.0) -> list[Word]:
    """Uma linha de tabela: cada célula (x0, texto) vira palavras separadas por espaço simples."""
    words: list[Word] = []
    for x0, text in cells:
        x = x0
        for part in text.split():
            words.append(word(part, x, top, size=size))
            x += 5.5 * len(part) + 3
    return words
