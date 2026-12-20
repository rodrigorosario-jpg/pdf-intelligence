# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Compara duas leituras da mesma página (layout e IA) item a item.

- as duas acham o item com o mesmo preço: fica a leitura por layout (tem coordenadas);
- acham com preços diferentes: fica a do layout, com aviso mostrando as duas;
- só uma acha: entra, com aviso de leitura única.
Quem decide o valor final, nesses casos, é a conferência humana.
"""

from __future__ import annotations

from dataclasses import replace

from ..core.config import Vocabulary
from ..core.contract import Issue, IssueCode, Severity
from ..extraction.rows import PageExtraction, RawRow
from ..normalization.money import NumberLocale, parse_price
from ..normalization.text import fold

Key = tuple[str, frozenset[str]]


def _key(row: RawRow, product: str | None) -> Key:
    name = product or (row.code.text if row.code else "")
    values = frozenset(fold(a.value.text) for a in row.attributes if fold(a.value.text))
    return fold(name), values


def _with_issue(row: RawRow, code: IssueCode, message: str) -> RawRow:
    issue = Issue(code=code, severity=Severity.WARNING, message=message[:300], page=row.page)
    return replace(row, issues=(*row.issues, issue))


def _keys(rows: list[RawRow]) -> list[Key]:
    """Chave com o nome herdado da linha anterior, para casar linhas sem nome."""
    keys, last = [], None
    for row in rows:
        product = row.product.text if row.product else last
        last = product
        keys.append(_key(row, product))
    return keys


def _loose_key(key: Key, pending: dict[Key, list[RawRow]]) -> Key:
    """Mesmo produto, variações em que uma contém a outra (ex.: a IA pôs "Preço" como variação).

    Só vale se houver exatamente um candidato; com dois ou mais, não dá para saber qual é.
    """
    name, values = key
    candidates = [
        other
        for other, rows in pending.items()
        if rows and other[0] == name and (other[1] <= values or values <= other[1])
    ]
    return candidates[0] if len(candidates) == 1 else key


def reconcile(
    layout: PageExtraction, llm: PageExtraction, locale: NumberLocale, vocab: Vocabulary
) -> list[RawRow]:
    def value(row: RawRow) -> object:
        parsed = parse_price(
            row.price.text, locale, vocab.availability["on_request"], vocab.availability["unavailable"]
        )
        return parsed.value if parsed.value is not None else parsed.availability

    pending: dict[Key, list[RawRow]] = {}
    for key, row in zip(_keys(llm.rows), llm.rows, strict=True):
        pending.setdefault(key, []).append(row)
    merged: list[RawRow] = []
    for key, row in zip(_keys(layout.rows), layout.rows, strict=True):
        twins = pending.get(key) or pending.get(_loose_key(key, pending))
        if not twins:
            merged.append(
                _with_issue(row, IssueCode.SINGLE_EXTRACTOR_ONLY, "Só a leitura por layout achou este item")
            )
            continue
        twin = twins.pop(0)
        if value(twin) != value(row):
            merged.append(
                _with_issue(
                    row,
                    IssueCode.EXTRACTORS_DISAGREE,
                    f"Leituras divergem: layout '{row.price.text}', IA '{twin.price.text}'",
                )
            )
        else:
            merged.append(row)
    for rows in pending.values():
        merged.extend(
            _with_issue(r, IssueCode.SINGLE_EXTRACTOR_ONLY, "Só a leitura por IA achou este item")
            for r in rows
        )
    return merged
