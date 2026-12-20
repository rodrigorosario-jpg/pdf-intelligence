# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Abre o PDF com limites e entrega, por página, as palavras e as características visuais.

Só lê: nenhum JavaScript, anexo ou ação do PDF é executado (pdfplumber/pdfminer e pdfium
não executam conteúdo ativo; não usamos nenhuma API que o faça).
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

import pdfplumber
import pypdfium2 as pdfium
from pdfminer.pdfdocument import PDFPasswordIncorrect
from pdfminer.pdfparser import PDFSyntaxError

from ..core.config import Limits
from ..core.errors import InvalidDocumentError, LimitExceededError
from ..extraction.geometry import Word, transpose
from .validation import VerifiedFile

BROKEN_GLYPH = "(cid:"
ROTATED_LINE_TOLERANCE = 0.5  # letras com topo a menos de meia altura estão na mesma linha
ROTATED_WORD_GAP = 0.25  # espaço maior que 1/4 do corpo da fonte separa palavras


@dataclass(frozen=True)
class PageData:
    number: int
    width: float
    height: float
    rotation: int
    words: tuple[Word, ...]
    image_boxes: tuple[tuple[float, float, float, float], ...]
    broken_glyph_ratio: float

    @property
    def image_area_ratio(self) -> float:
        area = sum(max(0.0, (x1 - x0)) * max(0.0, (b - t)) for x0, t, x1, b in self.image_boxes)
        return min(1.0, area / (self.width * self.height)) if self.width and self.height else 0.0


def count_pages(file: VerifiedFile, limits: Limits) -> int:
    """Conta páginas com pdfium (rápido) e recusa arquivo criptografado ou acima do limite."""
    try:
        pdf = pdfium.PdfDocument(str(file.path))
    except pdfium.PdfiumError as exc:
        raise InvalidDocumentError(f"PDF corrompido ou protegido por senha: {exc}") from exc
    try:
        pages = len(pdf)
    finally:
        pdf.close()
    if pages == 0:
        raise InvalidDocumentError("PDF sem páginas")
    if pages > limits.max_pages:
        raise LimitExceededError(f"PDF com {pages} páginas; o limite é {limits.max_pages}")
    return pages


def _struck_segments(page: pdfplumber.page.Page) -> list[tuple[float, float, float]]:
    """Traços horizontais finos (x0, x1, y), candidatos a risco sobre texto."""
    return [(ln["x0"], ln["x1"], ln["top"]) for ln in page.lines if abs(ln["top"] - ln["bottom"]) < 1.5]


def _is_struck(word: dict[str, float], segments: list[tuple[float, float, float]]) -> bool:
    middle = (word["top"] + word["bottom"]) / 2
    half = (word["bottom"] - word["top"]) / 3
    return any(
        abs(y - middle) <= half and x0 <= word["x0"] + 2 and x1 >= word["x1"] - 2 for x0, x1, y in segments
    )


def _is_bold(fontname: str) -> bool:
    return "Bold" in fontname or "Black" in fontname


def _words_from_rotated_chars(page: pdfplumber.page.Page, rotation: int) -> list[Word]:
    """Página com /Rotate e texto escrito "deitado": o pdfplumber não junta as letras em
    palavras nesse caso. Giramos cada letra para a orientação de leitura e juntamos aqui."""
    chars = [
        transpose(
            Word(c["text"], c["x0"], c["x1"], c["top"], c["bottom"], c["size"], _is_bold(c["fontname"])),
            page.width,
            page.height,
            rotation,
        )
        for c in page.chars
    ]
    chars.sort(key=lambda c: (c.top, c.x0))
    lines: list[list[Word]] = []
    for c in chars:
        if lines and abs(lines[-1][0].top - c.top) <= ROTATED_LINE_TOLERANCE * max(c.height, 1.0):
            lines[-1].append(c)
        else:
            lines.append([c])
    words: list[Word] = []
    for line in lines:
        current: list[Word] = []
        for c in sorted(line, key=lambda c: c.x0):
            gap = c.x0 - current[-1].x1 if current else 0.0
            if current and (c.text.isspace() or gap > ROTATED_WORD_GAP * c.size):
                words.append(_merge(current))
                current = []
            if not c.text.isspace():
                current.append(c)
        if current:
            words.append(_merge(current))
    return words


def _merge(chars: list[Word]) -> Word:
    return Word(
        "".join(c.text for c in chars),
        chars[0].x0,
        chars[-1].x1,
        min(c.top for c in chars),
        max(c.bottom for c in chars),
        max(c.size for c in chars),
        all(c.bold for c in chars),
    )


def _words(page: pdfplumber.page.Page) -> tuple[list[Word], float]:
    raw = page.extract_words(extra_attrs=["fontname", "size", "upright"])
    rotation = int(page.rotation or 0) % 360
    upright = sum(1 for w in raw if w.get("upright", True))
    if raw and rotation and upright < len(raw) / 2:
        words = _words_from_rotated_chars(page, rotation)
    else:
        segments = _struck_segments(page)
        words = [
            Word(
                text=w["text"],
                x0=w["x0"],
                x1=w["x1"],
                top=w["top"],
                bottom=w["bottom"],
                size=w["size"],
                bold=_is_bold(w["fontname"]),
                struck=_is_struck(w, segments),
            )
            for w in raw
        ]
    broken = sum(1 for w in words if BROKEN_GLYPH in w.text)
    ratio = broken / len(words) if words else 0.0
    return words, ratio


@contextmanager
def open_pages(file: VerifiedFile) -> Iterator[Iterator[PageData]]:
    try:
        pdf = pdfplumber.open(str(file.path))
    except (PDFSyntaxError, PDFPasswordIncorrect) as exc:
        raise InvalidDocumentError(f"Não foi possível abrir o PDF: {type(exc).__name__}") from exc

    def iterate() -> Iterator[PageData]:
        for number, page in enumerate(pdf.pages, start=1):
            words, broken = _words(page)
            rotation = int(page.rotation or 0) % 360
            # pdfplumber já informa largura e altura da página como ela é exibida
            width, height = float(page.width), float(page.height)
            boxes = tuple((img["x0"], img["top"], img["x1"], img["bottom"]) for img in page.images)
            yield PageData(number, width, height, rotation, tuple(words), boxes, broken)
            page.flush_cache()

    try:
        yield iterate()
    finally:
        pdf.close()
