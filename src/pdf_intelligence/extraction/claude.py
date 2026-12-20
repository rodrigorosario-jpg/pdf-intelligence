# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Segunda leitura da página com o Claude (opcional; ligada por configuração ou ``--ia``).

Custo e falhas: uma chamada por página, com tempo limite, número de tentativas limitado
(o SDK já repete erros passageiros com espera exponencial) e fallback de modelo do lado do
servidor quando o pedido é recusado.
"""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Any, Protocol

from ..core.config import Limits, LlmSettings
from ..core.errors import ConfigurationError, LlmError, TransientLlmError
from .llm import SYSTEM_PROMPT, USER_PROMPT, LlmPage, parse_page_json, single_page_pdf, to_extraction
from .rows import PageExtraction

FALLBACK_BETA = "server-side-fallback-2026-07-01"


class _Stream(Protocol):
    def __enter__(self) -> _Stream: ...
    def __exit__(self, *args: object) -> None: ...
    def get_final_message(self) -> Any: ...


class MessagesClient(Protocol):
    """O pedaço do SDK que usamos; nos testes entra um cliente falso."""

    def stream(self, **kwargs: Any) -> _Stream: ...


def default_client(settings: LlmSettings, limits: Limits) -> MessagesClient:
    try:
        import anthropic
    except ImportError as exc:
        raise ConfigurationError("Instale o extra de IA: pip install '.[llm]'") from exc
    client = anthropic.Anthropic(max_retries=settings.max_retries, timeout=limits.llm_timeout_seconds)
    return _SdkMessages(client.beta.messages)


class _SdkMessages:
    """Adapta o SDK à interface mínima ``MessagesClient`` (os testes usam um dublê dela)."""

    def __init__(self, messages: Any) -> None:
        self._messages = messages

    def stream(self, **kwargs: Any) -> _Stream:
        stream: _Stream = self._messages.stream(**kwargs)
        return stream


def _translate(exc: Exception) -> LlmError:
    try:
        import anthropic
    except ImportError:
        return LlmError(str(exc))
    transient = (anthropic.APIConnectionError, anthropic.RateLimitError, anthropic.InternalServerError)
    if isinstance(exc, transient):
        return TransientLlmError(f"API indisponível depois das tentativas: {type(exc).__name__}")
    return LlmError(f"Pedido recusado pela API: {type(exc).__name__}")


class ClaudePageReader:
    name = "llm:claude"

    def __init__(self, settings: LlmSettings, limits: Limits, client: MessagesClient | None = None) -> None:
        self._settings = settings
        self._client = client or default_client(settings, limits)

    def _request(self, pdf_bytes: bytes) -> LlmPage:
        document = {
            "type": "document",
            "source": {
                "type": "base64",
                "media_type": "application/pdf",
                "data": base64.standard_b64encode(pdf_bytes).decode(),
            },
        }
        try:
            with self._client.stream(
                model=self._settings.model,
                max_tokens=self._settings.max_output_tokens,
                system=SYSTEM_PROMPT,
                thinking={"type": "adaptive"},
                output_config={"effort": self._settings.effort},
                output_format=LlmPage,
                betas=[FALLBACK_BETA],
                fallbacks="default",
                messages=[{"role": "user", "content": [document, {"type": "text", "text": USER_PROMPT}]}],
            ) as stream:
                message = stream.get_final_message()
        except (LlmError, ConfigurationError):
            raise
        except Exception as exc:  # erros do SDK: traduzidos para o domínio, com a causa preservada
            raise _translate(exc) from exc
        return _parse(message)

    def read(self, pdf_path: Path, page_number: int) -> PageExtraction:
        page = self._request(single_page_pdf(pdf_path, page_number))
        return to_extraction(page, page_number, self.name)


def _parse(message: Any) -> LlmPage:
    stop = getattr(message, "stop_reason", None)
    if stop == "refusal":
        raise LlmError("O modelo recusou a página")
    if stop == "max_tokens":
        raise LlmError("Resposta da IA incompleta (limite de tokens)")
    parsed = getattr(message, "parsed_output", None)
    if isinstance(parsed, LlmPage):
        return parsed
    text = "".join(
        getattr(b, "text", "") for b in getattr(message, "content", []) if getattr(b, "type", "") == "text"
    )
    return parse_page_json(text)
