# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Datas no formato brasileiro (DD/MM/AAAA). Data impossível vira ``None``, nunca exceção."""

from __future__ import annotations

import re
from datetime import date

DATE_PATTERN = re.compile(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b")


def find_dates(text: str) -> list[date]:
    found = []
    for d, m, y in DATE_PATTERN.findall(text):
        try:
            found.append(date(int(y), int(m), int(d)))
        except ValueError:
            continue
    return found


def first_date(text: str) -> date | None:
    dates = find_dates(text)
    return dates[0] if dates else None
