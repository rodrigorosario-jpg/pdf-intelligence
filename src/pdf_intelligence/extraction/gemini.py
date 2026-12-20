# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Segunda leitura da página com o Gemini (Google AI Studio), no lugar do Claude.

Mesmas regras de ``llm.py``, as mesmas do Claude: o PDF vai como dado, separado das instruções de sistema; a
resposta precisa caber no mesmo modelo fechado (``LlmPage``); o modelo só copia o preço
como impresso e a conversão é feita pelo nosso código.

A chave vem de ``GEMINI_API_KEY`` (ou ``GOOGLE_API_KEY``), lida pelo próprio SDK.
Atenção: no plano gratuito do Google AI Studio, o Google pode usar o conteúdo enviado
para melhorar os produtos dele. Use só com documentos que podem sair da empresa.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol

from ..core.config import Limits, LlmSettings
from ..core.errors import ConfigurationError, LlmError, TransientLlmError
from .llm import SYSTEM_PROMPT, USER_PROMPT, LlmPage, parse_page_json, single_page_pdf, to_extraction
from .rows import PageExtraction

TRANSIENT_STATUS = (408, 429, 500, 502, 503, 504)
BLOCKED_FINISH = {"SAFETY", "RECITATION", "BLOCKLIST", "PROHIBITED_CONTENT", "SPII", "MODEL_ARMOR"}


class ModelsClient(Protocol):
    """O pedaço do SDK do Google que usamos; nos testes entra um dublê."""

    def generate_content(self, *, model: str, contents: Any, config: Any) -> Any: ...


def default_client(settings: LlmSettings, limits: Limits) -> ModelsClient:
    try:
        from google import genai
        from google.genai import types
    except ImportError as exc:
        raise ConfigurationError("Instale o extra do Gemini: pip install '.[gemini]'") from exc
    options = types.HttpOptions(
        timeout=limits.llm_timeout_seconds * 1000,
        retry_options=types.HttpRetryOptions(
            attempts=settings.max_retries + 1, http_status_codes=list(TRANSIENT_STATUS)
        ),
    )
    try:
        client = genai.Client(http_options=options)
    except ValueError as exc:  # o SDK levanta ValueError quando não acha a chave
        raise ConfigurationError("Defina GEMINI_API_KEY no ambiente ou no arquivo .env") from exc
    return _SdkModels(client)


class _SdkModels:
    """Guarda o ``Client`` vivo: se só ``client.models`` for guardado, o SDK fecha a conexão."""

    def __init__(self, client: Any) -> None:
        self._client = client

    def generate_content(self, *, model: str, contents: Any, config: Any) -> Any:
        return self._client.models.generate_content(model=model, contents=contents, config=config)


def _translate(exc: Exception) -> LlmError | ConfigurationError:
    """Erro transitório, chave inválida (para tudo, não adianta seguir) ou recusa do pedido."""
    try:
        from google.genai import errors
    except ImportError:
        return LlmError(type(exc).__name__)
    if isinstance(exc, errors.APIError):
        if exc.code in (401, 403) or "API_KEY_INVALID" in str(exc):
            return ConfigurationError(f"Chave do Gemini inválida ou sem permissão (HTTP {exc.code})")
        if exc.code in TRANSIENT_STATUS:
            return TransientLlmError(f"API do Gemini indisponível depois das tentativas (HTTP {exc.code})")
        return LlmError(f"Pedido recusado pela API do Gemini (HTTP {exc.code})")
    if isinstance(exc, (TimeoutError, ConnectionError)):
        return TransientLlmError(f"Sem resposta do Gemini: {type(exc).__name__}")
    return LlmError(f"Falha no SDK do Gemini: {type(exc).__name__}")


class GeminiPageReader:
    name = "llm:gemini"

    def __init__(self, settings: LlmSettings, limits: Limits, client: ModelsClient | None = None) -> None:
        self._settings = settings
        self._client = client or default_client(settings, limits)

    def _config(self) -> Any:
        from google.genai import types

        return types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            response_mime_type="application/json",
            response_json_schema=LlmPage.model_json_schema(),
            max_output_tokens=self._settings.max_output_tokens,
            temperature=0,
            thinking_config=types.ThinkingConfig(thinking_level=self._settings.gemini_thinking.upper()),
        )

    def _request(self, pdf_bytes: bytes) -> LlmPage:
        from google.genai import types
        from httpx2 import TransportError

        contents = [types.Part.from_bytes(data=pdf_bytes, mime_type="application/pdf"), USER_PROMPT]
        retries = self._settings.max_retries
        for attempt in range(retries + 1):
            try:
                response = self._client.generate_content(
                    model=self._settings.gemini_model, contents=contents, config=self._config()
                )
                break
            except TransportError as exc:  # conexão caída: o SDK só repete por código HTTP
                if attempt == retries:
                    raise TransientLlmError(f"Sem resposta do Gemini: {type(exc).__name__}") from exc
            except (LlmError, ConfigurationError):
                raise
            except Exception as exc:  # erros do SDK: traduzidos para o domínio, com a causa preservada
                raise _translate(exc) from exc
        return parse_response(response)

    def read(self, pdf_path: Path, page_number: int) -> PageExtraction:
        page = self._request(single_page_pdf(pdf_path, page_number))
        return to_extraction(page, page_number, self.name)


def _finish_reason(response: Any) -> str:
    candidates = getattr(response, "candidates", None) or []
    reason = getattr(candidates[0], "finish_reason", None) if candidates else None
    return str(getattr(reason, "value", reason or ""))


def parse_response(response: Any) -> LlmPage:
    feedback = getattr(response, "prompt_feedback", None)
    if feedback is not None and getattr(feedback, "block_reason", None):
        raise LlmError("O Gemini bloqueou a página")
    finish = _finish_reason(response)
    if finish in BLOCKED_FINISH:
        raise LlmError(f"O Gemini recusou a página ({finish})")
    if finish == "MAX_TOKENS":
        raise LlmError("Resposta da IA incompleta (limite de tokens)")
    parsed = getattr(response, "parsed", None)
    if isinstance(parsed, LlmPage):
        return parsed
    text = getattr(response, "text", None)
    if not text:
        raise LlmError("Resposta vazia do Gemini")
    return parse_page_json(text)
