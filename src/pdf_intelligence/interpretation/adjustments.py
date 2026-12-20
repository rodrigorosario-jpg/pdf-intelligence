# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Notas de rodapé e quadro de correções aplicados sobre os itens já lidos.

O que o documento diz sobre os próprios preços (promoção com prazo, errata, item que sai
de linha) muda o item, mas nunca apaga o que estava impresso: o valor impresso fica em
``raw`` e o item recebe um aviso que explica a mudança. Uma correção que não dá para
ligar a um item com segurança NÃO é aplicada; vira pendência do documento.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal

from ..core.config import Vocabulary
from ..core.contract import FieldValue, Issue, IssueCode, Origin, PriceItem, Severity, Source
from ..extraction.rows import Cell, RawRow
from ..normalization.dates import first_date
from ..normalization.money import NumberLocale, looks_like_money, parse_price
from ..normalization.text import fold, matches_any

EXTRACTOR = "notes"


@dataclass
class Draft:
    item: PriceItem
    row: RawRow


@dataclass
class AdjustmentReport:
    issues: list[Issue] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def _issue(code: IssueCode, severity: Severity, message: str, page: int | None) -> Issue:
    return Issue(code=code, severity=severity, message=message[:300], page=page)


def _date_field(when: date, evidence: str, page: int) -> FieldValue[date]:
    return FieldValue[date](
        value=when,
        raw=evidence[:200],
        origin=Origin.INFERRED,
        source=Source(page=page, extractor=EXTRACTOR, evidence=evidence[:200]),
    )


def _money_in(text: str) -> str | None:
    words = text.replace("R$", " ").split()
    for word in words:
        candidate = word.rstrip(".;:)")
        if looks_like_money(candidate):
            return candidate
    return None


def _price(text: str, locale: NumberLocale, vocab: Vocabulary) -> Decimal | None:
    return parse_price(
        text, locale, vocab.availability["on_request"], vocab.availability["unavailable"]
    ).value


def _full_price_copy(
    draft: Draft, value: Decimal, raw: str, starts: date, evidence: str, page: int, issue: Issue
) -> Draft:
    item = draft.item.model_copy(deep=True)
    item.item_id = f"{item.item_id}-cheio"
    item.price = FieldValue[Decimal](
        value=value,
        raw=raw,
        origin=Origin.INFERRED,
        source=Source(page=page, extractor=EXTRACTOR, evidence=evidence[:200]),
    )
    item.valid_from = _date_field(starts, evidence, page)
    item.valid_until = FieldValue.not_found()
    item.issues = [i for i in item.issues if i.code is not IssueCode.PROMOTION] + [issue]
    return Draft(item, draft.row)


def apply_footnotes(
    drafts: list[Draft], footnotes: dict[int, dict[str, str]], locale: NumberLocale, vocab: Vocabulary
) -> list[Draft]:
    """Promoção com prazo: o item vale até a data; o preço riscado volta a valer no dia seguinte."""
    out: list[Draft] = []
    for draft in drafts:
        out.append(draft)
        row = draft.row
        note = footnotes.get(row.page, {}).get(row.footnote_marker or "")
        struck = row.struck_price
        if note is None:
            if struck is not None:
                draft.item.issues.append(
                    _issue(
                        IssueCode.PROMOTION,
                        Severity.WARNING,
                        f"Há um preço riscado ao lado ({struck.text}); conferir qual vale",
                        row.page,
                    )
                )
            continue
        until = first_date(note)
        if until is None or not matches_any(note, vocab.notes["promotion"]):
            draft.item.issues.append(_issue(IssueCode.PROMOTION, Severity.INFO, f"Nota: {note}", row.page))
            continue
        draft.item.valid_until = _date_field(until, note, row.page)
        draft.item.issues.append(
            _issue(IssueCode.PROMOTION, Severity.INFO, f"Promoção até {until:%d/%m/%Y}", row.page)
        )
        if struck is not None and (value := _price(struck.text, locale, vocab)) is not None:
            info = _issue(
                IssueCode.PROMOTION,
                Severity.INFO,
                f"Preço cheio (impresso riscado) a partir de {until + timedelta(days=1):%d/%m/%Y}",
                row.page,
            )
            out.append(
                _full_price_copy(draft, value, struck.text, until + timedelta(days=1), note, row.page, info)
            )
    return out


def _targets(text: str, drafts: list[Draft]) -> tuple[list[Draft], bool]:
    """Itens citados pela correção: pelo código (ou nome) e, entre eles, pela variação citada.
    Devolve também se a variação afunilou (False = a correção não diz qual variação)."""
    folded = f" {fold(text)} "
    words = {w.strip("().,:;") for w in text.split()}
    candidates = [d for d in drafts if d.item.product_code.value and d.item.product_code.value in words]
    if not candidates:
        candidates = [
            d
            for d in drafts
            if d.item.product_name.value and f" {fold(d.item.product_name.value)} " in folded
        ]

    def score(d: Draft) -> int:
        return sum(1 for v in d.item.variation if v.value.value and f" {fold(v.value.value)} " in folded)

    best = max((score(d) for d in candidates), default=0)
    if best == 0:
        return candidates, False
    return [d for d in candidates if score(d) == best], True


def _apply_return(
    text: str,
    targets: list[Draft],
    when: date,
    value: Decimal,
    raw: str,
    page: int,
) -> list[Draft]:
    created: list[Draft] = []
    promo = [d for d in targets if d.item.price.value != value]
    full = [d for d in targets if d.item.price.value == value]
    starts = when + timedelta(days=1)
    for d in promo:
        if d.item.valid_until.value != when:
            d.item.valid_until = _date_field(when, text, page)
            d.item.issues.append(
                _issue(
                    IssueCode.CORRECTION_APPLIED,
                    Severity.WARNING,
                    f"Fim da promoção definido pelo quadro de correções: {text}",
                    page,
                )
            )
    for d in full:
        if d.item.valid_from.value == starts:
            d.item.issues.append(
                _issue(
                    IssueCode.CORRECTION_APPLIED,
                    Severity.INFO,
                    "Preço cheio confirmado pelo quadro de correções",
                    page,
                )
            )
    if promo and not any(d.item.valid_from.value == starts for d in full):
        issue = _issue(
            IssueCode.CORRECTION_APPLIED,
            Severity.WARNING,
            f"Preço depois da promoção criado a partir do quadro de correções: {text}",
            page,
        )
        created.extend(_full_price_copy(d, value, raw, starts, text, page, issue) for d in promo)
    return created


def _apply_price(text: str, targets: list[Draft], value: Decimal, raw: str, page: int) -> None:
    for d in targets:
        printed = d.item.price.raw
        d.item.price = FieldValue[Decimal](
            value=value,
            raw=printed,
            origin=Origin.INFERRED,
            source=Source(page=page, extractor=EXTRACTOR, evidence=text[:200]),
        )
        d.item.issues.append(
            _issue(
                IssueCode.CORRECTION_APPLIED,
                Severity.WARNING,
                f"Preço trocado pelo quadro de correções (impresso: {printed}; correção: {raw})",
                page,
            )
        )


def apply_corrections(
    drafts: list[Draft], corrections: list[tuple[int, Cell]], locale: NumberLocale, vocab: Vocabulary
) -> tuple[list[Draft], AdjustmentReport]:
    report = AdjustmentReport()
    created: list[Draft] = []
    for page, cell in corrections:
        text = cell.text
        report.notes.append(text[:200])
        targets, narrowed = _targets(text, drafts)
        when = first_date(text)
        raw = _money_in(text)
        value = _price(raw, locale, vocab) if raw else None
        if targets and when and value is not None and matches_any(text, vocab.notes["returns_to"]):
            created.extend(_apply_return(text, targets, when, value, raw or "", page))
        elif targets and when and matches_any(text, vocab.notes["discontinued"]):
            for d in targets:
                d.item.valid_until = _date_field(when, text, page)
                d.item.issues.append(
                    _issue(IssueCode.DISCONTINUED, Severity.INFO, f"Sai de linha em {when:%d/%m/%Y}", page)
                )
        elif targets and value is not None and (narrowed or len(targets) == 1):
            _apply_price(text, targets, value, raw or "", page)
        else:
            report.issues.append(
                _issue(
                    IssueCode.CORRECTION_NOT_MATCHED,
                    Severity.WARNING,
                    f"Correção não aplicada automaticamente (conferir à mão): {text}",
                    page,
                )
            )
    return drafts + created, report
