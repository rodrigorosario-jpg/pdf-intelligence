# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Classificação de trechos de texto: valor, código, medidas, marcador de lista."""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

from ..normalization.money import looks_like_money
from ..normalization.text import equals_any
from .geometry import Chunk, Line, Word

CODE = re.compile(r"^(?=.*\d)(?=.{2,16}$)[A-ZÀ-Ý0-9][A-ZÀ-Ý0-9\-./]*$")  # aceita ACÁ-39
DIMENSIONS = re.compile(
    r"(?:Ø\s*)?\d+(?:[.,]\d+)?\s*[x×X]\s*\d+(?:[.,]\d+)?(?:\s*[x×X]\s*\d+(?:[.,]\d+)?)?(?:\s*cm)?"
)
BULLET = re.compile(r"^(?:[•▪◦·\-–]|\(cid:\d+\))\s*")
CURRENCY_ONLY = {"R$", "US$", "$"}
TRAILING = ".;:"  # pontuação que o OCR (ou o texto corrido) gruda no fim do valor


@dataclass(frozen=True)
class Availability:
    on_request: tuple[str, ...]
    unavailable: tuple[str, ...]

    def is_marker(self, text: str) -> bool:
        return equals_any(text, self.on_request) or equals_any(text, self.unavailable)


def is_code(text: str) -> bool:
    return bool(CODE.match(text.strip()))


def label_words(text: str) -> int:
    """Palavras de um rótulo, sem contar símbolos soltos ("L × P × A" tem 3)."""
    return sum(1 for token in text.split() if any(ch.isalnum() for ch in token))


def is_dimensions(text: str) -> bool:
    return bool(DIMENSIONS.fullmatch(text.strip()))


def is_value(chunk: Chunk, availability: Availability) -> bool:
    return looks_like_money(chunk.text) or availability.is_marker(chunk.text)


def has_money(line: Line) -> bool:
    return any(looks_like_money(c.text) for c in line.chunks)


def _is_money_word(words: tuple[Word, ...], i: int) -> int:
    """Quantas palavras a partir de ``i`` formam um valor (0 se não formam)."""
    w = words[i].text
    nxt = words[i + 1].text if i + 1 < len(words) else ""
    if w in CURRENCY_ONLY and nxt and looks_like_money(f"{w} {nxt}"):
        return 2
    if re.fullmatch(r"\d{1,3}", w) and re.fullmatch(r"\d{3}(?:[.,]\d{2})?", nxt):
        return 2  # "1 000,00": milhar separado por espaço
    return 1 if looks_like_money(w) or looks_like_money(w.rstrip(TRAILING)) else 0


def _split_availability(words: tuple[Word, ...], availability: Availability) -> list[tuple[Word, ...]]:
    """Separa "sob consulta" no fim de um trecho de texto."""
    for size in (3, 2, 1):
        if len(words) > size and availability.is_marker(" ".join(w.text for w in words[-size:])):
            return [words[:-size], words[-size:]]
    return [words]


def refine(chunk: Chunk, availability: Availability) -> list[Chunk]:
    """Garante que um trecho é só texto ou só um valor (o espaçamento nem sempre separa)."""
    words = chunk.words
    parts: list[tuple[Word, ...]] = []
    text_run: list[Word] = []
    i = 0
    while i < len(words):
        span = _is_money_word(words, i)
        if span:
            if text_run:
                parts.extend(_split_availability(tuple(text_run), availability))
                text_run = []
            money = list(words[i : i + span])
            last = money[-1]
            if not looks_like_money(" ".join(w.text for w in money)):
                money[-1] = replace(last, text=last.text.rstrip(TRAILING))
            parts.append(tuple(money))
            i += span
        else:
            text_run.append(words[i])
            i += 1
    if text_run:
        parts.extend(_split_availability(tuple(text_run), availability))
    return [Chunk(p) for p in parts if p]


def refine_line(line: Line, availability: Availability) -> Line:
    return Line(tuple(part for c in line.chunks for part in refine(c, availability)))
