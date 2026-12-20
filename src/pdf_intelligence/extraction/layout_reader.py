# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Leitura de uma página pela posição das palavras (extrator determinístico, sem IA).

Ordem: linhas e trechos -> quadro de correções e notas de rodapé saem da página ->
regiões (tabelas lado a lado, colunas de cartões) -> em cada região, leitor de tabela ou
de lista -> o que nenhum leitor usou vira texto livre (metadados) ou valor pendente.
"""

from __future__ import annotations

import re

from ..core.config import Vocabulary
from ..normalization.money import looks_like_money
from ..normalization.text import matches_any
from .geometry import Line, Word, build_lines, median_height
from .list_reader import ListReader
from .regions import split_regions
from .rows import Cell, PageExtraction
from .table_reader import TableReader
from .tokens import BULLET, Availability, is_value, label_words, refine_line

FOOTNOTE = re.compile(r"^([*¹²³])\s*(?=\w)")
CORRECTION_GAP = 1.8  # linha de continuação de uma correção: até 1,8·h abaixo da anterior
MAX_HEADING_WORDS = 10
MIN_HEADER_CHUNKS = 3
MAX_LABEL_WORDS = 4
TITLE_SIZE_RATIO = 1.15  # título: fonte pelo menos 15% maior que a mediana da página
MAX_TITLES = 5


def _availability(vocab: Vocabulary) -> Availability:
    return Availability(vocab.availability["on_request"], vocab.availability["unavailable"])


class LayoutReader:
    name = "layout"

    def __init__(self, vocabulary: Vocabulary) -> None:
        self._vocab = vocabulary
        self._availability = _availability(vocabulary)
        self._tables = TableReader(vocabulary, self._availability)
        self._lists = ListReader(self._availability)

    def read(self, words: list[Word], page: int) -> PageExtraction:
        result = PageExtraction(page=page, extractor=self.name)
        if not words:
            return result
        unit = median_height(words)
        lines = [refine_line(ln, self._availability) for ln in build_lines(words, unit)]
        lines, result.corrections = self._take_corrections(lines, unit)
        lines, result.footnotes = _take_footnotes(lines)
        regions = split_regions(lines, unit, self._availability)
        leftover: list[Line] = list(regions.full_width)
        blocks = [block for region in regions.columns for block in self._vertical_blocks(region)]
        for index, region in enumerate(blocks):
            group_id = f"p{page}-r{index}"
            if self._tables.is_table(region, unit):
                table = self._tables.read(region, unit, page, group_id)
                result.rows.extend(table.rows)
                result.unresolved.extend(table.unresolved)
                leftover.extend(table.leftover)
            else:
                rows, rest = self._lists.read(region, page, group_id)
                result.rows.extend(rows)
                leftover.extend(rest)
        result.words = len(words)
        for line in leftover:
            result.unresolved.extend(Cell.of(c) for c in line.chunks if looks_like_money(c.text))
        # texto livre para os metadados: toda linha sem valor, inclusive títulos já usados
        text = [ln for ln in lines if not any(is_value(c, self._availability) for c in ln.chunks)]
        result.text_lines = [ln.text for ln in text]
        result.title_candidates = _titles(text, words)
        return result

    def _is_header_like(self, line: Line, nxt: Line | None) -> bool:
        return (
            nxt is not None
            and len(line.chunks) >= MIN_HEADER_CHUNKS
            and not any(is_value(c, self._availability) for c in line.chunks)
            and all(label_words(c.text) <= MAX_LABEL_WORDS for c in line.chunks)
            and any(is_value(c, self._availability) for c in nxt.chunks)
        )

    def _vertical_blocks(self, lines: list[Line]) -> list[list[Line]]:
        """Corta a região num novo cabeçalho de tabela que aparece depois de linhas com
        valor: duas tabelas, uma embaixo da outra, com colunas diferentes."""
        blocks: list[list[Line]] = [[]]
        seen_value = False
        for i, line in enumerate(lines):
            nxt = lines[i + 1] if i + 1 < len(lines) else None
            if seen_value and self._is_header_like(line, nxt):
                blocks.append([])
                seen_value = False
            blocks[-1].append(line)
            seen_value = seen_value or any(is_value(c, self._availability) for c in line.chunks)
        return [b for b in blocks if b]

    def _is_correction_heading(self, line: Line) -> bool:
        words = line.text.split()
        return len(words) <= MAX_HEADING_WORDS and matches_any(
            " ".join(words[:4]), self._vocab.notes["correction_headings"]
        )

    def _take_corrections(self, lines: list[Line], unit: float) -> tuple[list[Line], list[Cell]]:
        """Remove o quadro de correções. Exige item marcado logo abaixo do título, para não
        confundir com a linha do sumário que só cita o quadro."""
        for i, line in enumerate(lines):
            nxt = lines[i + 1] if i + 1 < len(lines) else None
            if not self._is_correction_heading(line) or nxt is None or not BULLET.match(nxt.text):
                continue
            items: list[list[Line]] = []
            j = i + 1
            while j < len(lines):
                current = lines[j]
                if BULLET.match(current.text):
                    items.append([current])
                elif items and current.top - items[-1][-1].bottom <= CORRECTION_GAP * unit:
                    items[-1].append(current)
                else:
                    break
                j += 1
            cells = [
                Cell(BULLET.sub("", " ".join(ln.text for ln in group)).strip(), group[0].chunks[0].bbox)
                for group in items
            ]
            return lines[:i] + lines[j:], cells
        return lines, []


def _take_footnotes(lines: list[Line]) -> tuple[list[Line], dict[str, str]]:
    """Trechos que começam com marcador ("* Promoção válida...") são notas de rodapé."""
    notes: dict[str, str] = {}
    kept: list[Line] = []
    for line in lines:
        chunks = []
        for chunk in line.chunks:
            match = FOOTNOTE.match(chunk.text)
            if match and any(ch.isalpha() for ch in chunk.text) and not looks_like_money(chunk.text):
                notes[match.group(1)] = FOOTNOTE.sub("", chunk.text).strip()
            else:
                chunks.append(chunk)
        if chunks:
            kept.append(Line(tuple(chunks)))
    return kept, notes


def _titles(lines: list[Line], words: list[Word]) -> list[str]:
    sizes = sorted(w.size for w in words if w.size)
    if not sizes:
        return []
    body = sizes[len(sizes) // 2]
    chunks = [c for ln in lines for c in ln.chunks if c.size >= TITLE_SIZE_RATIO * body]
    chunks.sort(key=lambda c: (-c.size, c.top))
    return [c.text for c in chunks[:MAX_TITLES]]
