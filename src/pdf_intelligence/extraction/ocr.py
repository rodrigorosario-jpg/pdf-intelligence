# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""OCR de páginas escaneadas. A interface ``OcrEngine`` permite trocar o tesseract por outro motor."""

from __future__ import annotations

import re
from pathlib import Path
from statistics import median
from typing import Protocol

import pypdfium2 as pdfium
import pytesseract
from PIL import Image, ImageFilter

from ..core.config import Limits, OcrSettings
from ..core.errors import ConfigurationError, LimitExceededError, OcrError
from ..normalization.money import looks_like_money
from .geometry import Word

MIN_OSD_CONFIDENCE = 2.0
DENOISE_SIZE = 3
SYMBOL_MIN_CONFIDENCE = 0.5  # palavra só de símbolos: exige mais confiança
POINTS_PER_INCH = 72


class OcrEngine(Protocol):
    def read_page(self, pdf_path: Path, page_number: int) -> list[Word]:
        """Palavras da página, em pontos do PDF, já na orientação de leitura."""
        ...


class TesseractOcr:
    """Renderiza com pdfium (sem subprocess) e reconhece com tesseract, com tempo limite."""

    def __init__(self, settings: OcrSettings, limits: Limits) -> None:
        self._settings = settings
        self._limits = limits
        try:
            pytesseract.get_tesseract_version()
        except pytesseract.TesseractNotFoundError as exc:
            raise ConfigurationError("tesseract não está instalado (ver README)") from exc

    def _render(self, pdf_path: Path, page_number: int) -> Image.Image:
        scale = self._settings.dpi / POINTS_PER_INCH
        pdf = pdfium.PdfDocument(str(pdf_path))
        try:
            page = pdf[page_number - 1]
            width, height = page.get_size()
            if width * height * scale * scale > self._limits.max_render_pixels:
                raise LimitExceededError(f"Página {page_number} grande demais para OCR")
            image: Image.Image = page.render(scale=scale, grayscale=True).to_pil()
            return image
        finally:
            pdf.close()

    def _orientation(self, image: Image.Image) -> int:
        try:
            osd = pytesseract.image_to_osd(image, timeout=self._limits.ocr_timeout_seconds)
        except (pytesseract.TesseractError, RuntimeError):
            return 0  # OSD falha em página com pouco texto; seguimos sem girar
        rotate = re.search(r"Rotate: (\d+)", osd)
        confidence = re.search(r"Orientation confidence: ([\d.]+)", osd)
        if rotate and confidence and float(confidence.group(1)) >= MIN_OSD_CONFIDENCE:
            return int(rotate.group(1))
        return 0

    def _recognize(self, image: Image.Image, page_number: int) -> list[Word]:
        try:
            data = pytesseract.image_to_data(
                image,
                lang=self._settings.language,
                config="--psm 6",
                output_type=pytesseract.Output.DICT,
                timeout=self._limits.ocr_timeout_seconds,
            )
        except RuntimeError as exc:  # pytesseract sinaliza tempo esgotado com RuntimeError
            raise OcrError(
                f"OCR passou de {self._limits.ocr_timeout_seconds}s na página {page_number}"
            ) from exc
        except pytesseract.TesseractError as exc:
            raise OcrError(f"OCR falhou na página {page_number}: {exc.message}") from exc
        return _words_from_tesseract(data, POINTS_PER_INCH / self._settings.dpi)

    def read_page(self, pdf_path: Path, page_number: int) -> list[Word]:
        image = self._render(pdf_path, page_number)
        rotation = self._orientation(image)
        if rotation:
            image = image.rotate(-rotation, expand=True)
        words = self._recognize(image, page_number)
        if self._settings.denoise and mean_confidence(words) < self._settings.denoise_below_confidence:
            # leitura ruim: tenta de novo com filtro de mediana 3x3 (tira o "chuvisco" de scan ruim) e
            # fica com a leitura de maior confiança média. Só nas páginas ruins: num scan limpo o
            # filtro pode apagar texto fino (medido na página 5 da amostra real).
            cleaned = self._recognize(image.filter(ImageFilter.MedianFilter(DENOISE_SIZE)), page_number)
            if mean_confidence(cleaned) > mean_confidence(words):
                words = cleaned
        return drop_noise(words, self._settings.min_word_confidence)


def mean_confidence(words: list[Word]) -> float:
    confs = [w.confidence for w in words if w.confidence is not None]
    return sum(confs) / len(confs) if confs else 0.0


def drop_noise(words: list[Word], min_confidence: float) -> list[Word]:
    """Descarta manchas que o OCR leu como texto: confiança muito baixa, ou só símbolos com
    confiança baixa. Um "—" bem lido fica (é "sem preço" na tabela). Valores com formato de
    preço ficam sempre (vão para a conferência se a confiança for baixa)."""

    def keep(w: Word) -> bool:
        if w.confidence is None or looks_like_money(w.text):
            return True
        threshold = min_confidence if any(ch.isalnum() for ch in w.text) else SYMBOL_MIN_CONFIDENCE
        return w.confidence >= threshold

    return [w for w in words if keep(w)]


def _words_from_tesseract(data: dict[str, list[object]], scale: float) -> list[Word]:
    """Agrupa pela linha que o tesseract reconheceu e alinha o topo das palavras dela.

    Uma página escaneada costuma vir um pouco torta; alinhar pela linha do OCR evita que
    uma linha da tabela seja partida em duas.
    """
    lines: dict[tuple[int, int, int], list[Word]] = {}
    for i, raw in enumerate(data["text"]):
        text = str(raw).strip()
        conf = float(str(data["conf"][i]))
        if not text or conf < 0:
            continue
        x, y, w, h = (float(str(data[k][i])) * scale for k in ("left", "top", "width", "height"))
        key = (int(str(data["block_num"][i])), int(str(data["par_num"][i])), int(str(data["line_num"][i])))
        lines.setdefault(key, []).append(Word(text, x, x + w, y, y + h, size=h, confidence=conf / 100))
    words: list[Word] = []
    for line in lines.values():
        top = median(w.top for w in line)
        height = median(w.height for w in line)
        words.extend(
            Word(w.text, w.x0, w.x1, top, top + height, w.size, confidence=w.confidence) for w in line
        )
    return words
