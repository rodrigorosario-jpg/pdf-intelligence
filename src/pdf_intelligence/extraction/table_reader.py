# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Leitor de tabelas por posição, sem nomes de coluna fixos.

1. Colunas de valor: bordas direitas dos valores monetários que se repetem.
2. Cabeçalho: a linha sem valores logo acima da primeira linha com valor que tenha texto
   sobre alguma coluna de valor. Sem cabeçalho, as colunas de texto saem do alinhamento.
3. Papel de cada coluna: primeiro pelo vocabulário (dado), depois pelo conteúdo
   (códigos, medidas). O produto é a primeira coluna de texto que sobra, à esquerda.
4. Cada linha com valor é uma âncora; linhas sem valor próximas a ela (nome em duas
   linhas, descrição) pertencem a ela.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from enum import StrEnum
from statistics import median

from ..core.config import Vocabulary
from ..normalization.money import looks_like_money
from ..normalization.text import equals_any, matches_any
from .geometry import Chunk, Line, Word
from .rows import Attribute, Cell, RawRow
from .tokens import Availability, is_code, is_dimensions, is_value, label_words

VALUE_CLUSTER = 1.5  # alturas de palavra para juntar bordas direitas na mesma coluna
VALUE_MATCH = 3.0  # distância máxima entre um valor e a borda da coluna
HEADER_LOOKBACK = 4  # linhas acima da primeira linha com valor
HEADER_GAP = 4.0  # um espaço maior que isso (em alturas) separa o cabeçalho de outro bloco
HEADER_MAX_WORDS = 4  # rótulo de coluna é curto; frase longa é título ou nota
BAND_DISTANCE = 2.2  # linha sem valor pertence à âncora mais próxima até esta distância
SHORT_VALUE_WORDS = 4  # valor de variação é curto ("Laca branca"); descrição é frase
CONTENT_RATIO = 0.6  # fração mínima de células para decidir o papel pelo conteúdo
FOOTNOTE_MARKERS = ("*", "¹", "²", "³")


class Role(StrEnum):
    CODE = "code"
    PRODUCT = "product"
    DIMENSIONS = "dimensions"
    ATTRIBUTE = "attribute"
    PRICE = "price"
    NOT_PRICE = "not_price"
    NOTE = "note"  # observação depois dos preços: vai para a descrição, não para a variação


@dataclass
class Column:
    x0: float
    x1: float
    label: str = ""
    role: Role = Role.ATTRIBUTE
    group: str | None = None
    cells: list[str] = field(default_factory=list)
    names_inside: bool = False  # coluna de código que também traz o nome (empilhado)


@dataclass
class TableResult:
    rows: list[RawRow]
    unresolved: list[Cell]
    leftover: list[Line]


def _value_columns(rows: list[Line], unit: float, availability: Availability) -> list[Column]:
    """Colunas de valor pela borda direita. "—" e "sob consulta" também contam: uma coluna
    inteira de "—" ainda é uma coluna de preço (sem preço naquela variação)."""
    chunks = sorted((c for ln in rows for c in ln.chunks if is_value(c, availability)), key=lambda c: c.x1)
    clusters: list[list[Chunk]] = []
    for c in chunks:
        if clusters and c.x1 - clusters[-1][-1].x1 <= VALUE_CLUSTER * unit:
            clusters[-1].append(c)
        else:
            clusters.append([c])
    min_support = 2 if len(rows) >= 3 else 1
    return [
        Column(min(c.x0 for c in cl), median(c.x1 for c in cl), role=Role.PRICE)
        for cl in clusters
        if len(cl) >= min_support
    ]


def _overlaps(chunk: Chunk, col: Column, unit: float) -> bool:
    return chunk.x1 >= col.x0 - unit and chunk.x0 <= col.x1 + unit


def _find_header(
    lines: list[Line], first_row: int, values: list[Column], unit: float, availability: Availability
) -> int | None:
    below = lines[first_row]
    for i in range(first_row - 1, max(-1, first_row - 1 - HEADER_LOOKBACK), -1):
        line = lines[i]
        if any(is_value(c, availability) for c in line.chunks) or below.top - line.bottom > HEADER_GAP * unit:
            return None
        short = all(
            label_words(c.text) <= HEADER_MAX_WORDS or _spans_values(c, values, unit) for c in line.chunks
        )
        if (
            short
            and len(line.chunks) >= 2
            and any(_overlaps(c, v, unit) for c in line.chunks for v in values)
        ):
            return i
        below = line
    return None


def _spans_values(chunk: Chunk, values: list[Column], unit: float) -> bool:
    return sum(1 for v in values if _overlaps(chunk, v, unit)) >= 2


def _explode(chunk: Chunk, values: list[Column], unit: float) -> list[Chunk]:
    """Rótulos de várias colunas grudados num trecho só (comum no OCR): separa pela coluna
    de valor que está embaixo de cada palavra."""
    if not _spans_values(chunk, values, unit):
        return [chunk]
    parts: list[list[Word]] = []
    owners: list[int | None] = []
    for word in chunk.words:
        owner = next((i for i, v in enumerate(values) if v.x0 - unit <= word.center_x <= v.x1 + unit), None)
        if parts and owners[-1] == owner:
            parts[-1].append(word)
        else:
            parts.append([word])
            owners.append(owner)
    return [Chunk(tuple(p)) for p in parts]


def _nearest_value_column(chunk: Chunk, values: list[Column], unit: float) -> Column | None:
    best = min(values, key=lambda v: abs(v.x1 - chunk.x1), default=None)
    if best and (abs(best.x1 - chunk.x1) <= VALUE_MATCH * unit or _overlaps(chunk, best, 0)):
        return best
    return None


def _apply_header(header: Line, values: list[Column], unit: float, group_line: Line | None) -> list[Column]:
    text_columns = []
    for chunk in (part for c in header.chunks for part in _explode(c, values, unit)):
        target = next((v for v in values if _overlaps(chunk, v, unit)), None)
        if target is not None and not target.label:
            target.label = chunk.text
        elif target is None:
            text_columns.append(Column(chunk.x0, chunk.x1, chunk.text))
    if group_line is not None:
        for v in values:
            owners = [c for c in group_line.chunks if c.x0 <= v.x1]
            v.group = owners[-1].text if owners else None
    return text_columns


def _text_columns_by_alignment(anchors: list[Line], unit: float, availability: Availability) -> list[Column]:
    starts = sorted(c.x0 for ln in anchors for c in ln.chunks if not is_value(c, availability))
    columns: list[Column] = []
    for x in starts:
        if columns and x - columns[-1].x0 <= VALUE_CLUSTER * unit:
            continue
        columns.append(Column(x, x))
    return columns


def _text_column_for(chunk: Chunk, columns: list[Column], values: list[Column], unit: float) -> Column | None:
    """A coluna de texto vai do seu início até o começo da próxima coluna (de texto ou de
    valor). Trecho antes da primeira coluna ou depois de uma coluna de valor sem coluna de
    texto em seguida é ruído (comum no OCR) e é descartado."""
    candidates = [c for c in columns if c.x0 - unit <= chunk.x0]
    if not candidates:
        return columns[0] if columns and chunk.x1 >= columns[0].x0 - unit else None
    column = candidates[-1]
    if any(column.x0 < v.x0 and v.x1 + unit < chunk.x0 for v in values):
        return None
    return column


def _text_role(col: Column, vocab: Vocabulary) -> Role:
    cols = vocab.columns
    filled = [c for c in col.cells if c]

    def mostly(test: Callable[[str], bool]) -> bool:
        return bool(filled) and sum(map(test, filled)) >= CONTENT_RATIO * len(filled)

    label = col.label
    if label and (equals_any(label, cols["not_price"]) or matches_any(label, cols["not_price"])):
        return Role.NOT_PRICE  # quantidade, peso, IPI...: não é variação do produto
    if label and matches_any(label, cols["dimensions"]):
        return Role.DIMENSIONS
    if mostly(is_code) or (label and equals_any(label, cols["code"])):
        return Role.CODE  # o conteúdo manda: "Item" com códigos é código
    if label and matches_any(label, cols["product"]):
        return Role.PRODUCT
    if mostly(is_dimensions):
        return Role.DIMENSIONS
    return Role.ATTRIBUTE


def _assign_roles(text_cols: list[Column], values: list[Column], vocab: Vocabulary) -> None:
    last_price = max((v.x1 for v in values if v.role is Role.PRICE), default=None)
    for col in values:
        if col.label and (
            equals_any(col.label, vocab.columns["not_price"]) or matches_any(col.label, ("%",))
        ):
            col.role = Role.NOT_PRICE
    for col in text_cols:
        col.role = _text_role(col, vocab)
        after_prices = last_price is not None and col.x0 > last_price
        if col.role is Role.ATTRIBUTE and (after_prices or matches_any(col.label, vocab.columns["notes"])):
            col.role = Role.NOTE
    names_with_codes = any(c.role is Role.CODE and c.names_inside for c in text_cols)
    if names_with_codes:
        # o nome já está junto do código; uma coluna "Descrição" curta é a variação (ex.: acabamento)
        for col in text_cols:
            filled = [c for c in col.cells if c]
            if (
                col.role is Role.PRODUCT
                and filled
                and all(label_words(c) <= SHORT_VALUE_WORDS for c in filled)
            ):
                col.role = Role.ATTRIBUTE
    if not names_with_codes and not any(c.role is Role.PRODUCT for c in text_cols):
        rest = [c for c in text_cols if c.role is Role.ATTRIBUTE and any(c.cells)]
        if rest:
            rest[0].role = Role.PRODUCT


@dataclass
class _Band:
    anchor: Line
    lines: list[Line]


def _bands(body: list[Line], anchors: list[Line], unit: float) -> tuple[list[_Band], list[Line]]:
    bands = [_Band(a, [a]) for a in anchors]
    leftover: list[Line] = []
    for line in body:
        if line in anchors:
            continue
        nearest = min(bands, key=lambda b: abs(b.anchor.top - line.top))
        if abs(nearest.anchor.top - line.top) <= BAND_DISTANCE * unit:
            nearest.lines.append(line)
        else:
            leftover.append(line)
    for b in bands:
        b.lines.sort(key=lambda ln: ln.top)
    return bands, leftover


class TableReader:
    name = "layout:table"

    def __init__(self, vocabulary: Vocabulary, availability: Availability) -> None:
        self._vocab = vocabulary
        self._availability = availability

    def is_table(self, lines: list[Line], unit: float) -> bool:
        """Tem cabeçalho sobre os valores, ou linhas com várias colunas de texto alinhadas."""
        rows = self._rows(lines)
        if not rows:
            return False
        values = _value_columns(rows, unit, self._availability)
        first = lines.index(rows[0])
        if values and _find_header(lines, first, values, unit, self._availability) is not None:
            return True
        texts = [sum(1 for c in r.chunks if not is_value(c, self._availability)) for r in rows]
        return median(texts) >= 2

    def _rows(self, lines: list[Line]) -> list[Line]:
        return [ln for ln in lines if any(looks_like_money(c.text) for c in ln.chunks)]

    def read(self, lines: list[Line], unit: float, page: int, group_id: str) -> TableResult:
        rows = self._rows(lines)
        values = _value_columns(rows, unit, self._availability)
        if not values:
            return TableResult([], [], lines)
        first = lines.index(rows[0])
        header_idx = _find_header(lines, first, values, unit, self._availability)
        top = header_idx if header_idx is not None else first
        group_line = lines[header_idx - 1] if header_idx and header_idx > 0 else None
        if group_line is not None and not all(c.x0 >= values[0].x0 - 4 * unit for c in group_line.chunks):
            group_line = None
        text_cols = (
            _apply_header(lines[header_idx], values, unit, group_line)
            if header_idx is not None
            else _text_columns_by_alignment(rows, unit, self._availability)
        )
        body = lines[top + (1 if header_idx is not None else 0) :]
        bands, leftover = _bands(body, self._anchors(body, values, unit), unit)
        cells = [self._split_band(b, text_cols, values, unit) for b in bands]
        for col in text_cols:
            col.cells = [next((c.text for c in by_col.get(id(col), [])), "") for by_col, _, _ in cells]
            stacked = sum(1 for by_col, _, _ in cells if _has_code_and_name(by_col.get(id(col), [])))
            col.names_inside = bool(cells) and stacked >= CONTENT_RATIO * len(cells)
        _assign_roles(text_cols, values, self._vocab)
        result = TableResult([], [], lines[:top] + leftover)
        for by_col, by_value, stray in cells:
            result.unresolved.extend(Cell.of(c) for c in stray if not c.struck)
            struck = next((c for c in stray if c.struck), None)
            result.rows.extend(self._make_rows(by_col, by_value, struck, text_cols, values, page, group_id))
        return result

    def _anchors(self, body: list[Line], values: list[Column], unit: float) -> list[Line]:
        """Linhas que abrem uma faixa: têm um valor que é preço ou que cai numa coluna de valores."""
        return [
            ln
            for ln in body
            if any(
                looks_like_money(c.text) or _nearest_value_column(c, values, unit)
                for c in ln.chunks
                if is_value(c, self._availability)
            )
        ]

    def _split_band(
        self, band: _Band, text_cols: list[Column], values: list[Column], unit: float
    ) -> tuple[dict[int, list[Chunk]], dict[int, Chunk], list[Chunk]]:
        by_col: dict[int, list[Chunk]] = {}
        by_value: dict[int, Chunk] = {}
        stray: list[Chunk] = []
        for line in band.lines:
            for chunk in line.chunks:
                if line is band.anchor and is_value(chunk, self._availability):
                    col = _nearest_value_column(chunk, values, unit)
                    if col is not None and id(col) not in by_value and not chunk.struck:
                        by_value[id(col)] = chunk
                    else:
                        stray.append(chunk)
                    continue
                text_col = _text_column_for(chunk, text_cols, values, unit)
                if text_col is not None:
                    by_col.setdefault(id(text_col), []).append(chunk)
        return by_col, by_value, stray

    def _make_rows(
        self,
        by_col: dict[int, list[Chunk]],
        by_value: dict[int, Chunk],
        struck: Chunk | None,
        text_cols: list[Column],
        values: list[Column],
        page: int,
        group_id: str,
    ) -> list[RawRow]:
        identity, notes, dims, attributes = _by_role(by_col, text_cols)
        code, product, description = _identity(identity)
        if notes:
            text = " ".join(c.text for c in notes)
            joined = f"{description.text} · {text}" if description else text
            description = Cell(joined, description.bbox if description else notes[0].bbox)
        marker = None
        if product and product.text.endswith(FOOTNOTE_MARKERS):
            marker, product = (
                product.text[-1],
                Cell(product.text[:-1].strip(), product.bbox, product.confidence),
            )
        attributes, marker = _strip_markers(attributes, marker)
        prices = [v for v in values if v.role is Role.PRICE and id(v) in by_value]
        several_prices = len(prices) > 1 or sum(1 for x in values if x.role is Role.PRICE) > 1
        rows = []
        for v in prices:
            extra = (Attribute(v.group or "Coluna de preço", Cell(v.label)),) if several_prices else ()
            rows.append(
                RawRow(
                    page=page,
                    extractor=self.name,
                    group_id=group_id,
                    price=Cell.of(by_value[id(v)]),
                    code=code,
                    product=product,
                    description=description,
                    dimensions=Cell.of(dims) if dims else None,
                    attributes=tuple(attributes) + extra,
                    struck_price=Cell.of(struck) if struck else None,
                    footnote_marker=marker,
                    price_column=v.label or None,
                )
            )
        return rows


def _by_role(
    by_col: dict[int, list[Chunk]], text_cols: list[Column]
) -> tuple[list[Chunk], list[Chunk], Chunk | None, list[Attribute]]:
    """Distribui os pedaços da faixa por papel: identidade, notas, medidas e variações."""
    identity: list[Chunk] = []
    notes: list[Chunk] = []
    dims: Chunk | None = None
    attributes: list[Attribute] = []
    for col in text_cols:
        chunks = by_col.get(id(col), [])
        if col.role in (Role.CODE, Role.PRODUCT):
            identity.extend(chunks)
        elif col.role is Role.DIMENSIONS and chunks:
            dims = chunks[0]
        elif col.role is Role.NOTE and chunks:
            notes.extend(chunks)
        elif chunks and col.role is not Role.NOT_PRICE:
            first = chunks[0]
            text = " ".join(c.text for c in chunks)
            attributes.append(Attribute(col.label or "Variação", Cell(text, first.bbox, first.confidence)))
    return identity, notes, dims, attributes


def _has_code_and_name(chunks: list[Chunk]) -> bool:
    return any(is_code(c.text) for c in chunks) and any(not is_code(c.text) for c in chunks)


def _identity(chunks: list[Chunk]) -> tuple[Cell | None, Cell | None, Cell | None]:
    """Separa código, nome e descrição quando dividem a mesma coluna (ex.: empilhados)."""
    code = product = None
    description: list[Chunk] = []
    for chunk in chunks:
        if code is None and is_code(chunk.text):
            code = Cell.of(chunk)
        elif product is None:
            product = Cell.of(chunk)
        else:
            description.append(chunk)
    desc = Cell(" ".join(c.text for c in description), description[0].bbox) if description else None
    return code, product, desc


def _strip_markers(attributes: list[Attribute], marker: str | None) -> tuple[list[Attribute], str | None]:
    cleaned = []
    for attr in attributes:
        text = attr.value.text
        if text.endswith(FOOTNOTE_MARKERS):
            marker = text[-1]
            attr = Attribute(attr.name, Cell(text[:-1].strip(), attr.value.bbox, attr.value.confidence))
        cleaned.append(attr)
    return cleaned, marker
