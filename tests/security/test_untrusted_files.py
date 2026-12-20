# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""PDFs são entrada não confiável: o arquivo é recusado antes de qualquer parser quando não deve ser lido."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from reportlab.pdfgen import canvas

from pdf_intelligence.core.config import Settings, load_settings
from pdf_intelligence.core.errors import InvalidDocumentError, LimitExceededError, UnsafePathError
from pdf_intelligence.ingestion.reader import count_pages
from pdf_intelligence.ingestion.validation import verify_file
from pdf_intelligence.pipeline import build_pipeline
from tests.conftest import PdfMaker

PAGE = [(40, 100, "texto", "Helvetica", 10)]


def test_non_pdf_with_pdf_extension(tmp_path: Path, settings: Settings) -> None:
    fake = tmp_path / "planilha.pdf"
    fake.write_bytes(b"PK\x03\x04 zip disfarcado")
    with pytest.raises(InvalidDocumentError, match="assinatura"):
        verify_file(fake, settings.limits)


def test_wrong_extension(make_pdf: PdfMaker, settings: Settings) -> None:
    pdf = make_pdf([PAGE])
    renamed = pdf.with_suffix(".exe")
    pdf.rename(renamed)
    with pytest.raises(InvalidDocumentError, match="Extensão"):
        verify_file(renamed, settings.limits)


def test_empty_file(tmp_path: Path, settings: Settings) -> None:
    empty = tmp_path / "vazio.pdf"
    empty.touch()
    with pytest.raises(InvalidDocumentError):
        verify_file(empty, settings.limits)


def test_oversized_file(make_pdf: PdfMaker) -> None:
    small = load_settings(environ={"PDFI_LIMITS__MAX_FILE_BYTES": "100"})
    with pytest.raises(LimitExceededError):
        verify_file(make_pdf([PAGE]), small.limits)


def test_too_many_pages(make_pdf: PdfMaker) -> None:
    small = load_settings(environ={"PDFI_LIMITS__MAX_PAGES": "2"})
    pdf = make_pdf([PAGE, PAGE, PAGE])
    with pytest.raises(LimitExceededError, match="3 páginas"):
        count_pages(verify_file(pdf, small.limits), small.limits)


def test_encrypted_pdf_is_refused(tmp_path: Path, settings: Settings) -> None:
    path = tmp_path / "senha.pdf"
    c = canvas.Canvas(str(path), encrypt="segredo")
    c.drawString(40, 700, "protegido")
    c.save()
    with pytest.raises(InvalidDocumentError):
        build_pipeline(settings, use_llm=False).process(path)


def test_truncated_pdf_is_refused(make_pdf: PdfMaker, settings: Settings) -> None:
    pdf = make_pdf([PAGE])
    pdf.write_bytes(pdf.read_bytes()[:200])
    with pytest.raises(InvalidDocumentError):
        build_pipeline(settings, use_llm=False).process(pdf)


def test_symlink_is_refused(make_pdf: PdfMaker, tmp_path: Path, settings: Settings) -> None:
    link = tmp_path / "link.pdf"
    os.symlink(make_pdf([PAGE]), link)
    with pytest.raises(UnsafePathError):
        verify_file(link, settings.limits)


def test_path_outside_input_folder(make_pdf: PdfMaker, tmp_path: Path, settings: Settings) -> None:
    pdf = make_pdf([PAGE])
    inbox = tmp_path / "entrada"
    inbox.mkdir()
    with pytest.raises(UnsafePathError):
        verify_file(inbox / ".." / pdf.name, settings.limits, base_dir=inbox)


def test_pixel_limit_blocks_huge_page_render(tmp_path: Path) -> None:
    from pdf_intelligence.extraction.ocr import TesseractOcr

    pytest.importorskip("pytesseract")
    path = tmp_path / "gigante.pdf"
    c = canvas.Canvas(str(path), pagesize=(14400, 14400))  # 200 x 200 polegadas
    c.drawString(40, 700, "x")
    c.save()
    settings = load_settings(environ={})
    try:
        ocr = TesseractOcr(settings.ocr, settings.limits)
    except Exception:  # noqa: BLE001 - sem tesseract, o teste não se aplica
        pytest.skip("tesseract não instalado")
    with pytest.raises(LimitExceededError):
        ocr.read_page(path, 1)
