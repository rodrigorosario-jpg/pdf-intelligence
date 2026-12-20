# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Leitura de valores monetários em qualquer formato comum, com detecção de locale por documento.

Decisão: inteiros sem separador ("10234", "2") nunca são preço; podem ser código ou quantidade.
Valores ambíguos ("1.234" sem centavos) são lidos, mas sempre marcados para conferência.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from enum import StrEnum

from ..core.contract import Availability, IssueCode
from .text import equals_any

_CURRENCY = r"(?:R\$|US\$|\$|BRL|USD)?\s*"
PT_FULL = re.compile(rf"^{_CURRENCY}\d{{1,3}}(?:[.\s\u00a0]\d{{3}})*,\d{{2}}$")
PT_DASH = re.compile(rf"^{_CURRENCY}\d{{1,3}}(?:\.\d{{3}})*,-{{1,2}}$")
PT_PLAIN = re.compile(rf"^{_CURRENCY}\d{{4,}},\d{{2}}$")
EN_FULL = re.compile(rf"^{_CURRENCY}\d{{1,3}}(?:,\d{{3}})+\.\d{{2}}$")
DOT_CENTS = re.compile(rf"^{_CURRENCY}\d{{1,3}}\.\d{{2}}$")  # "12.50": inglês ou ambíguo
THOUSANDS_ONLY = re.compile(rf"^{_CURRENCY}\d{{1,3}}(?:\.\d{{3}})+$")  # "2.350": milhar sem centavos
CURRENCY_INTEGER = re.compile(r"^(?:R\$|US\$|\$)\s*\d+$")  # "R$ 2350"


class NumberLocale(StrEnum):
    PT_BR = "pt_BR"
    EN_US = "en_US"


@dataclass(frozen=True)
class ParsedPrice:
    value: Decimal | None
    availability: Availability
    issues: tuple[IssueCode, ...] = field(default_factory=tuple)


def _compact(text: str) -> str:
    return text.strip().replace("\u00a0", " ")


def looks_like_money(text: str) -> bool:
    """Tem formato de valor monetário? (Não diz qual é o valor.)"""
    t = _compact(text)
    return any(
        p.match(t) for p in (PT_FULL, PT_DASH, PT_PLAIN, EN_FULL, DOT_CENTS, THOUSANDS_ONLY, CURRENCY_INTEGER)
    )


def detect_locale(samples: list[str]) -> NumberLocale:
    """Decide pt-BR ou en-US pela maioria das amostras que só um dos formatos explica."""
    pt = sum(1 for s in samples if PT_FULL.match(_compact(s)) or PT_PLAIN.match(_compact(s)))
    en = sum(1 for s in samples if EN_FULL.match(_compact(s)) or DOT_CENTS.match(_compact(s)))
    return NumberLocale.EN_US if en > pt else NumberLocale.PT_BR


def _to_decimal(digits: str) -> Decimal | None:
    try:
        return Decimal(digits)
    except InvalidOperation:
        return None


def _numeric(t: str) -> str:
    return re.sub(r"^(?:R\$|US\$|\$|BRL|USD)\s*", "", t).strip()


def _pt(n: str) -> Decimal | None:
    return _to_decimal(re.sub(r"[.\s]", "", n).replace(",", "."))


def _read(t: str, n: str, locale: NumberLocale) -> tuple[Decimal | None, list[IssueCode]]:
    """Tenta cada formato, do mais específico ao mais ambíguo."""
    pt = locale is NumberLocale.PT_BR
    if PT_FULL.match(t) or PT_PLAIN.match(t):
        return _pt(n), []
    if PT_DASH.match(t):
        return _to_decimal(n.split(",")[0].replace(".", "")), []
    if EN_FULL.match(t):
        return _to_decimal(n.replace(",", "")), []
    if DOT_CENTS.match(t):
        return _to_decimal(n), [IssueCode.PRICE_AMBIGUOUS_FORMAT] if pt else []
    if THOUSANDS_ONLY.match(t):
        if pt:
            return _to_decimal(n.replace(".", "")), [IssueCode.PRICE_WITHOUT_CENTS]
        return _to_decimal(n), [IssueCode.PRICE_AMBIGUOUS_FORMAT]
    if CURRENCY_INTEGER.match(t):
        return _to_decimal(n), [IssueCode.PRICE_WITHOUT_CENTS]
    return None, []


def parse_price(
    text: str,
    locale: NumberLocale,
    on_request: tuple[str, ...],
    unavailable: tuple[str, ...],
) -> ParsedPrice:
    t = _compact(text)
    if equals_any(t, on_request):
        return ParsedPrice(None, Availability.ON_REQUEST)
    if equals_any(t, unavailable):
        return ParsedPrice(None, Availability.UNAVAILABLE)
    value, issues = _read(t, _numeric(t), locale)
    if value is None:
        return ParsedPrice(None, Availability.UNREADABLE, (IssueCode.PRICE_UNREADABLE,))
    return ParsedPrice(value.quantize(Decimal("0.01")), Availability.PRICED, tuple(issues))
