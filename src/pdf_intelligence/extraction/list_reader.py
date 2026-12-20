# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Leitor de listas e cartões: "rótulo ........ R$ preço", agrupados sob títulos.

Estrutura reconhecida, sem depender de palavras fixas:
- título do produto: linha sem valor, em negrito ou maior que o corpo (ou, sem fonte,
  a primeira linha sem valor depois de um bloco de opções);
- linha de grupo: começa com um código ("BAS-180 · 180 × 90 × 76 cm");
- opção: rótulo + valor; um valor riscado ao lado vira o preço anterior/cheio.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from statistics import median

from ..normalization.money import looks_like_money
from .geometry import Chunk, Line, strip_leaders
from .rows import Attribute, Cell, RawRow
from .tokens import DIMENSIONS, Availability, is_code, is_value

HEADING_SIZE_RATIO = 1.1
FOOTNOTE_MARKERS = ("*", "¹", "²", "³")


@dataclass
class _Context:
    product: Cell | None = None
    description: list[str] = field(default_factory=list)
    code: Cell | None = None
    dimensions: Cell | None = None
    model: Cell | None = None
    after_option: bool = True


def _group_line(line: Line) -> tuple[Cell, Cell | None, Cell | None] | None:
    first = line.chunks[0].words[0].text
    if not is_code(first):
        return None
    rest = re.sub(rf"^{re.escape(first)}\s*[·\-–:|]?\s*", "", line.text)
    dims_match = DIMENSIONS.search(rest)
    dims = Cell(dims_match.group(0).removesuffix("cm").strip()) if dims_match else None
    model_text = DIMENSIONS.sub("", rest).strip(" ·-–|")
    model = Cell(model_text) if model_text and model_text != "cm" else None
    bbox = line.chunks[0].bbox
    return Cell(first, bbox, line.chunks[0].confidence), dims, model


class ListReader:
    name = "layout:list"

    def __init__(self, availability: Availability) -> None:
        self._availability = availability

    def read(self, lines: list[Line], page: int, group_id: str) -> tuple[list[RawRow], list[Line]]:
        body_sizes = [ln.size for ln in lines if self._is_option(ln) and ln.size]
        body = median(body_sizes) if body_sizes else 0.0
        ctx = _Context()
        rows: list[RawRow] = []
        leftover: list[Line] = []
        for line in lines:
            if self._is_option(line):
                rows.append(self._option(line, ctx, page, group_id))
                ctx.after_option = True
                continue
            group = _group_line(line)
            if group is not None:
                ctx.code, ctx.dimensions, ctx.model = group
                ctx.after_option = False
                continue
            if line.text.startswith(FOOTNOTE_MARKERS):
                leftover.append(line)
            elif self._is_heading(line, body, ctx):
                ctx.product, ctx.description = Cell(line.text, line.chunks[0].bbox), []
                ctx.code = ctx.dimensions = ctx.model = None
                ctx.after_option = False
            elif ctx.product is not None and ctx.code is None:
                ctx.description.append(line.text)
            else:
                leftover.append(line)
        return rows, leftover

    def _is_option(self, line: Line) -> bool:
        return any(looks_like_money(c.text) for c in line.chunks) or (
            len(line.chunks) >= 2 and self._availability.is_marker(line.chunks[-1].text)
        )

    @staticmethod
    def _is_heading(line: Line, body_size: float, ctx: _Context) -> bool:
        has_fonts = body_size > 0 and line.size > 0
        if has_fonts and (line.bold or line.size > HEADING_SIZE_RATIO * body_size):
            return True
        return not has_fonts and ctx.after_option

    def _option(self, line: Line, ctx: _Context, page: int, group_id: str) -> RawRow:
        labels = [c for c in line.chunks if not is_value(c, self._availability)]
        values = [c for c in line.chunks if is_value(c, self._availability)]
        current = [c for c in values if not c.struck] or values
        struck = next((c for c in values if c.struck), None)
        label = strip_leaders(" ".join(c.text for c in labels))
        marker = label[-1] if label.endswith(FOOTNOTE_MARKERS) else None
        label = label.rstrip("".join(FOOTNOTE_MARKERS)).strip()
        attributes = []
        if ctx.model is not None:
            attributes.append(Attribute("Modelo", ctx.model))
        if label:
            attributes.append(Attribute("Opção", Cell(label, _bbox(labels), _conf(labels))))
        description = Cell(" ".join(ctx.description)) if ctx.description else None
        return RawRow(
            page=page,
            extractor=self.name,
            group_id=group_id,
            price=Cell.of(current[-1]),
            code=ctx.code,
            product=ctx.product,
            description=description,
            dimensions=ctx.dimensions,
            attributes=tuple(attributes),
            struck_price=Cell.of(struck) if struck else None,
            footnote_marker=marker,
        )


def _bbox(chunks: list[Chunk]) -> tuple[float, float, float, float] | None:
    if not chunks:
        return None
    return (
        chunks[0].bbox[0],
        min(c.bbox[1] for c in chunks),
        chunks[-1].bbox[2],
        max(c.bbox[3] for c in chunks),
    )


def _conf(chunks: list[Chunk]) -> float | None:
    confs = [c.confidence for c in chunks if c.confidence is not None]
    return min(confs) if confs else None
