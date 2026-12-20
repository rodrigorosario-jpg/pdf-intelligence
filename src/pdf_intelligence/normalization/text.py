# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Normalização de texto: comparação sem acento, espaços e caracteres de controle."""

from __future__ import annotations

import re
import unicodedata

_SPACES = re.compile(r"\s+")
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def clean(text: str) -> str:
    """Remove controles, unifica espaços e aplica NFKC. Não muda o conteúdo visível."""
    text = unicodedata.normalize("NFKC", text)
    text = _CONTROL.sub("", text)
    return _SPACES.sub(" ", text).strip()


def fold(text: str) -> str:
    """Chave de comparação: sem acento, minúsculas, só letras, dígitos e espaço."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().casefold()
    return _SPACES.sub(" ", re.sub(r"[^a-z0-9%]+", " ", text)).strip()


def matches_any(text: str, phrases: tuple[str, ...]) -> bool:
    """O texto (dobrado) contém alguma das frases do vocabulário?"""
    folded = f" {fold(text)} "
    return any(f" {fold(p)} " in folded for p in phrases if fold(p))


def equals_any(text: str, phrases: tuple[str, ...]) -> bool:
    """Igualdade sem acento; frases só de símbolos ("—") são comparadas como estão."""
    raw, folded = text.strip(), fold(text)
    for phrase in phrases:
        folded_phrase = fold(phrase)
        if folded_phrase and folded == folded_phrase:
            return True
        if not folded_phrase and raw == phrase.strip():
            return True
    return False
