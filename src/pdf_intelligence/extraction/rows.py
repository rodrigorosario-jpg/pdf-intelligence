# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Representação intermediária: o que um extrator encontrou, ainda sem interpretação.

Extratores diferentes (leitura por layout, IA) devolvem o mesmo formato, para que as
camadas seguintes não saibam de onde veio cada linha.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..core.contract import Issue
from .geometry import Chunk


@dataclass(frozen=True)
class Cell:
    text: str
    bbox: tuple[float, float, float, float] | None = None
    confidence: float | None = None

    @classmethod
    def of(cls, chunk: Chunk) -> Cell:
        return cls(chunk.text, chunk.bbox, chunk.confidence)


@dataclass(frozen=True)
class Attribute:
    name: str
    value: Cell


@dataclass(frozen=True)
class RawRow:
    page: int
    extractor: str
    group_id: str  # mesma tabela ou lista: usado para herdar o nome e comparar preços vizinhos
    price: Cell
    code: Cell | None = None
    product: Cell | None = None
    description: Cell | None = None
    dimensions: Cell | None = None
    attributes: tuple[Attribute, ...] = ()
    struck_price: Cell | None = None
    footnote_marker: str | None = None  # ex.: "*" no fim do nome, ligado a uma nota de rodapé
    price_column: str | None = None  # rótulo da coluna de preço, quando há várias
    issues: tuple[Issue, ...] = ()  # avisos da leitura (ex.: extratores discordam)


@dataclass
class PageExtraction:
    page: int
    extractor: str
    rows: list[RawRow] = field(default_factory=list)
    unresolved: list[Cell] = field(default_factory=list)
    footnotes: dict[str, str] = field(default_factory=dict)
    corrections: list[Cell] = field(default_factory=list)
    text_lines: list[str] = field(default_factory=list)  # linhas fora das tabelas (metadados, notas)
    title_candidates: list[str] = field(default_factory=list)  # textos maiores que o corpo, do maior ao menor
    words: int = 0
