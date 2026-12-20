# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Configuração tipada, lida de TOML e sobrescrita por variáveis de ambiente ``PDFI_SECAO__CHAVE``."""

from __future__ import annotations

import os
import tomllib
from collections.abc import MutableMapping
from enum import StrEnum
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .errors import ConfigurationError

CONFIG_DIR = Path(__file__).resolve().parents[1] / "defaults"  # vai junto no pacote instalado
ENV_PREFIX = "PDFI_"


class _Frozen(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Limits(_Frozen):
    max_file_bytes: int = Field(52_428_800, gt=0)
    max_pages: int = Field(300, gt=0)
    ocr_timeout_seconds: int = Field(60, gt=0)
    llm_timeout_seconds: int = Field(180, gt=0)
    max_render_pixels: int = Field(40_000_000, gt=0)
    max_document_seconds: int = Field(600, gt=0)  # só no modo isolado (um processo por documento)
    max_memory_mb: int = Field(2048, gt=0)  # idem; limite de memória do processo filho


class OcrSettings(_Frozen):
    language: str = "por"
    dpi: int = Field(300, ge=100, le=600)
    denoise: bool = True  # segunda leitura com filtro de mediana quando a primeira é ruim
    denoise_below_confidence: float = Field(0.75, ge=0, le=1)
    min_word_confidence: float = Field(0.25, ge=0, le=1)  # abaixo disso, palavra sem formato de preço é ruído


class ValidationSettings(_Frozen):
    ocr_min_confidence: float = Field(0.50, ge=0, le=1)
    outlier_ratio: float = Field(3.0, gt=1)
    document_outlier_ratio: float = Field(50.0, gt=1)


class LlmMode(StrEnum):
    FALLBACK = "fallback"  # só nas páginas em que a leitura por layout não achou itens ou teve dúvida
    ALWAYS = "always"  # todas as páginas: duas leituras independentes, comparadas item a item


class LlmProvider(StrEnum):
    CLAUDE = "claude"
    GEMINI = "gemini"


class LlmSettings(_Frozen):
    enabled: bool = False
    provider: LlmProvider = LlmProvider.CLAUDE
    mode: LlmMode = LlmMode.FALLBACK
    model: str = "claude-opus-5-5"
    gemini_model: str = "gemini-3.8-flash"
    gemini_thinking: Literal["low", "medium", "high"] = "low"
    effort: str = "high"
    max_output_tokens: int = Field(32_000, gt=0)
    max_retries: int = Field(3, ge=0, le=5)


class Vocabulary(_Frozen):
    """Palavras usadas para interpretar cabeçalhos e notas (ver defaults/vocabulary.toml)."""

    columns: dict[str, tuple[str, ...]]
    availability: dict[str, tuple[str, ...]]
    notes: dict[str, tuple[str, ...]]
    metadata: dict[str, tuple[str, ...]]


class Settings(_Frozen):
    limits: Limits = Limits()
    ocr: OcrSettings = OcrSettings()
    validation: ValidationSettings = ValidationSettings()
    llm: LlmSettings = LlmSettings()
    vocabulary: Vocabulary


def _read_toml(path: Path) -> dict[str, object]:
    try:
        with path.open("rb") as handle:
            return tomllib.load(handle)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ConfigurationError(f"Não consegui ler a configuração {path.name}: {exc}") from exc


def _apply_env_overrides(data: dict[str, object], environ: dict[str, str]) -> None:
    for key, value in environ.items():
        if not key.startswith(ENV_PREFIX) or "__" not in key:
            continue
        section, _, name = key[len(ENV_PREFIX) :].lower().partition("__")
        target = data.setdefault(section, {})
        if isinstance(target, dict):
            target[name] = value


def load_env_file(path: Path, environ: MutableMapping[str, str] | None = None) -> list[str]:
    """Lê um arquivo ``.env`` simples (CHAVE=valor) sem sobrescrever o que já está no ambiente.

    Devolve só os nomes carregados, nunca os valores, para poderem ir ao log.
    """
    target = os.environ if environ is None else environ
    if not path.is_file():
        return []
    loaded = []
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.strip().partition("=")
        key = key.removeprefix("export ").strip()
        if not sep or not key or key.startswith("#") or key in target:
            continue
        value = value.strip().strip('"').strip("'")
        if value:
            target[key] = value
            loaded.append(key)
    return loaded


def load_settings(
    config_file: Path | None = None,
    vocabulary_file: Path | None = None,
    environ: dict[str, str] | None = None,
) -> Settings:
    """Carrega a configuração. A ordem de prioridade é: ambiente > arquivo > padrão."""
    data = _read_toml(config_file or CONFIG_DIR / "default.toml")
    _apply_env_overrides(data, dict(os.environ) if environ is None else environ)
    data["vocabulary"] = _read_toml(vocabulary_file or CONFIG_DIR / "vocabulary.toml")
    try:
        return Settings.model_validate(data)
    except ValidationError as exc:
        raise ConfigurationError(f"Configuração inválida: {exc}") from exc
