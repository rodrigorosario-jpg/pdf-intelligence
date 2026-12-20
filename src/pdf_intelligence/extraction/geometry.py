# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Primitivas geométricas: palavras, trechos (chunks) e linhas.

Todos os limiares são relativos à altura mediana das palavras da página, nunca em pontos
fixos: assim o mesmo código serve para fontes e escalas diferentes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from statistics import median

LEADER = re.compile(r"^[.·…_]+$")

# Frações da altura mediana da palavra (h)
LINE_TOLERANCE = 0.55  # palavras com topo a menos de 0,55·h estão na mesma linha
CHUNK_GAP = 1.1  # espaço maior que 1,1·h separa dois trechos (células)


@dataclass(frozen=True)
class Word:
    text: str
    x0: float
    x1: float
    top: float
    bottom: float
    size: float = 0.0
    bold: bool = False
    struck: bool = False
    confidence: float | None = None  # só no OCR

    @property
    def height(self) -> float:
        return self.bottom - self.top

    @property
    def center_x(self) -> float:
        return (self.x0 + self.x1) / 2


@dataclass(frozen=True)
class Chunk:
    """Palavras vizinhas numa linha: o equivalente a uma célula."""

    words: tuple[Word, ...]

    @property
    def text(self) -> str:
        return " ".join(w.text for w in self.words)

    @property
    def x0(self) -> float:
        return self.words[0].x0

    @property
    def x1(self) -> float:
        return self.words[-1].x1

    @property
    def top(self) -> float:
        return min(w.top for w in self.words)

    @property
    def bottom(self) -> float:
        return max(w.bottom for w in self.words)

    @property
    def bold(self) -> bool:
        return all(w.bold for w in self.words)

    @property
    def size(self) -> float:
        return max(w.size for w in self.words)

    @property
    def struck(self) -> bool:
        return any(w.struck for w in self.words)

    @property
    def confidence(self) -> float | None:
        confs = [w.confidence for w in self.words if w.confidence is not None]
        return min(confs) if confs else None

    @property
    def bbox(self) -> tuple[float, float, float, float]:
        return (round(self.x0, 1), round(self.top, 1), round(self.x1, 1), round(self.bottom, 1))


@dataclass(frozen=True)
class Line:
    chunks: tuple[Chunk, ...]

    @property
    def text(self) -> str:
        return " ".join(c.text for c in self.chunks)

    @property
    def top(self) -> float:
        return min(c.top for c in self.chunks)

    @property
    def bottom(self) -> float:
        return max(c.bottom for c in self.chunks)

    @property
    def x0(self) -> float:
        return self.chunks[0].x0

    @property
    def x1(self) -> float:
        return self.chunks[-1].x1

    @property
    def size(self) -> float:
        return max(c.size for c in self.chunks)

    @property
    def bold(self) -> bool:
        return all(c.bold for c in self.chunks)


def median_height(words: list[Word]) -> float:
    heights = [w.height for w in words if w.height > 0]
    return median(heights) if heights else 10.0


def _split_chunks(words: list[Word], gap: float) -> tuple[Chunk, ...]:
    chunks: list[list[Word]] = []
    for w in words:
        if LEADER.match(w.text):
            if chunks and chunks[-1]:
                chunks.append([])  # pontilhado separa o rótulo do preço
            continue
        if chunks and chunks[-1] and w.x0 - chunks[-1][-1].x1 <= gap:
            chunks[-1].append(w)
        else:
            chunks.append([w])
    return tuple(Chunk(tuple(c)) for c in chunks if c)


def build_lines(words: list[Word], unit: float | None = None) -> list[Line]:
    """Agrupa palavras em linhas (pela altura) e cada linha em trechos (pelos espaços)."""
    if not words:
        return []
    h = unit or median_height(words)
    rows: list[list[Word]] = []
    for w in sorted(words, key=lambda w: (w.top, w.x0)):
        if rows and abs(rows[-1][0].top - w.top) <= LINE_TOLERANCE * h:
            rows[-1].append(w)
        else:
            rows.append([w])
    lines = []
    for row in rows:
        chunks = _split_chunks(sorted(row, key=lambda w: w.x0), CHUNK_GAP * h)
        if chunks:
            lines.append(Line(chunks))
    return lines


def strip_leaders(text: str) -> str:
    return re.sub(r"[\s.·…_]{3,}$", "", text).strip()


def transpose(word: Word, page_width: float, page_height: float, rotation: int) -> Word:
    """Leva a palavra de uma página com /Rotate para o sistema de leitura normal.

    ``page_width``/``page_height`` são as medidas da página como exibida (já girada).
    """
    if rotation == 90:
        return replace(
            word, x0=word.top, x1=word.bottom, top=page_width - word.x1, bottom=page_width - word.x0
        )
    if rotation == 270:
        return replace(
            word, x0=page_height - word.bottom, x1=page_height - word.top, top=word.x0, bottom=word.x1
        )
    if rotation == 180:
        return replace(
            word,
            x0=page_width - word.x1,
            x1=page_width - word.x0,
            top=page_height - word.bottom,
            bottom=page_height - word.top,
        )
    return word
