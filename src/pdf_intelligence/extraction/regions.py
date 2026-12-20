# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Divide a página em regiões independentes (tabelas lado a lado, cartões em colunas).

Sinal usado: numa linha com preço, um texto que começa logo depois de um valor indica que
começou outra tabela à direita. A página é cortada ali quando: isso se repete na mesma
posição em algumas linhas, quase nenhuma linha com preço atravessa o corte (há uma
"calha" entre as colunas) e o lado direito também tem preços (senão é só uma coluna de
observação da mesma tabela). Linhas que atravessam o corte (títulos, notas longas) ficam numa
região própria de "largura total".
"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise

from .geometry import Chunk, Line
from .tokens import Availability, is_value

MIN_SUPPORT_ROWS = 2
MAX_CROSSING_RATIO = 0.1  # linhas com preço que podem atravessar a calha
MIN_RIGHT_VALUE_ROWS = 2
CLUSTER_TOLERANCE = 2.0  # em alturas de palavra
MAX_DEPTH = 3


@dataclass(frozen=True)
class Regions:
    columns: list[list[Line]]
    full_width: list[Line]


def _has_letter(chunk: Chunk) -> bool:
    return any(ch.isalpha() for ch in chunk.text)


def _split_candidates(rows: list[Line], availability: Availability) -> list[float]:
    starts = []
    for line in rows:
        chunks = line.chunks
        for left, right in pairwise(chunks):
            # só texto com letras abre outra região (um "2" de quantidade não abre)
            if is_value(left, availability) and not is_value(right, availability) and _has_letter(right):
                starts.append(right.x0)
    return starts


def _gutter_middle(lines: list[Line], start: float) -> float:
    """Meio da calha: entre a borda direita mais à direita antes do corte e o início do
    trecho mais à esquerda depois dela (títulos da coluna da direita podem começar antes
    das opções)."""
    left = max((c.x1 for ln in lines for c in ln.chunks if c.x1 < start), default=start)
    right = min((c.x0 for ln in lines for c in ln.chunks if left < c.x0 <= start), default=start)
    return (left + right) / 2


def _best_split(rows: list[Line], lines: list[Line], unit: float, availability: Availability) -> float | None:
    starts = sorted(_split_candidates(rows, availability))
    best: list[float] = []
    for s in starts:
        group = [x for x in starts if abs(x - s) <= CLUSTER_TOLERANCE * unit]
        if len(group) > len(best):
            best = group
    if len(best) < MIN_SUPPORT_ROWS:
        return None
    split = _gutter_middle(lines, min(best))
    crossing = sum(1 for ln in rows if any(c.x0 < split < c.x1 for c in ln.chunks))
    right_values = sum(
        1 for ln in rows if any(c.x0 >= split and is_value(c, availability) for c in ln.chunks)
    )
    if crossing > MAX_CROSSING_RATIO * len(rows) or right_values < MIN_RIGHT_VALUE_ROWS:
        return None
    return split


def _partition(lines: list[Line], split: float) -> tuple[list[Line], list[Line], list[Line]]:
    left: list[Line] = []
    right: list[Line] = []
    full: list[Line] = []
    for line in lines:
        if any(c.x0 < split < c.x1 for c in line.chunks):
            full.append(line)
            continue
        lc: tuple[Chunk, ...] = tuple(c for c in line.chunks if c.x1 <= split)
        rc: tuple[Chunk, ...] = tuple(c for c in line.chunks if c.x0 >= split)
        if lc:
            left.append(Line(lc))
        if rc:
            right.append(Line(rc))
    return left, right, full


def split_regions(lines: list[Line], unit: float, availability: Availability, depth: int = 0) -> Regions:
    rows = [ln for ln in lines if any(is_value(c, availability) for c in ln.chunks)]
    split = _best_split(rows, lines, unit, availability) if depth < MAX_DEPTH else None
    if split is None:
        return Regions([lines], [])
    left, right, full = _partition(lines, split)
    left_regions = split_regions(left, unit, availability, depth + 1)
    right_regions = split_regions(right, unit, availability, depth + 1)
    return Regions(
        left_regions.columns + right_regions.columns,
        full + left_regions.full_width + right_regions.full_width,
    )
