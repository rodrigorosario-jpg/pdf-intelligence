# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Herança de código e nome do produto entre linhas.

Tabelas costumam escrever o nome só na primeira linha de cada produto. A regra:
- linha sem nome herda o nome da linha anterior do mesmo grupo (tabela ou lista);
- se também não tem código, herda o código;
- na primeira linha de um grupo, herda do último grupo da página anterior, mas só se os
  dois grupos têm a mesma assinatura (mesmas colunas de preço e de atributo): é a mesma
  tabela continuando na página seguinte.
Tudo que é herdado sai como INFERRED, com aviso informativo; nada é inventado.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..extraction.rows import Cell, RawRow


@dataclass(frozen=True)
class ResolvedRow:
    row: RawRow
    code: Cell | None
    product: Cell | None
    code_inherited: bool = False
    product_inherited: bool = False
    inherited_from_page: int | None = None


def _signature(rows: list[RawRow]) -> tuple[frozenset[str], frozenset[str]]:
    prices = frozenset(r.price_column or "" for r in rows)
    attributes = frozenset(a.name for r in rows for a in r.attributes)
    return prices, attributes


def _inherit(row: RawRow, previous: ResolvedRow | None) -> ResolvedRow:
    if row.product is not None or previous is None or previous.product is None:
        return ResolvedRow(row, row.code, row.product)
    inherit_code = row.code is None
    return ResolvedRow(
        row,
        previous.code if inherit_code else row.code,
        previous.product,
        code_inherited=inherit_code and previous.code is not None,
        product_inherited=True,
        inherited_from_page=previous.row.page,
    )


def resolve_identity(rows: list[RawRow]) -> list[ResolvedRow]:
    """Mantém a ordem das linhas. ``rows`` deve estar na ordem do documento."""
    groups: dict[str, list[RawRow]] = {}
    for row in rows:
        groups.setdefault(row.group_id, []).append(row)
    resolved: list[ResolvedRow] = []
    last_group: tuple[tuple[frozenset[str], frozenset[str]], ResolvedRow, int] | None = None
    for group_rows in groups.values():
        signature = _signature(group_rows)
        page = group_rows[0].page
        previous: ResolvedRow | None = None
        if last_group is not None and last_group[0] == signature and last_group[2] == page - 1:
            previous = last_group[1]
        for row in group_rows:
            current = _inherit(row, previous)
            resolved.append(current)
            previous = current
        if previous is not None:
            last_group = (signature, previous, group_rows[-1].page)
    return resolved
