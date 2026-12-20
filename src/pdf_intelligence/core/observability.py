# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Logs estruturados em JSON, com identificador de execução e de documento.

Nunca registre conteúdo do documento nos logs: só contagens, tempos, páginas e códigos de erro.
"""

from __future__ import annotations

import contextvars
import json
import logging
import sys
import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

_run_id: contextvars.ContextVar[str] = contextvars.ContextVar("run_id", default="-")
_document_id: contextvars.ContextVar[str] = contextvars.ContextVar("document_id", default="-")

LOGGER_NAME = "pdf_intelligence"


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "run_id": _run_id.get(),
            "document_id": _document_id.get(),
            "event": record.getMessage(),
        }
        extra = getattr(record, "fields", None)
        if isinstance(extra, dict):
            payload.update(extra)
        if record.exc_info:
            payload["error_type"] = record.exc_info[0].__name__ if record.exc_info[0] else None
        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(JsonFormatter())
    logger = logging.getLogger(LOGGER_NAME)
    logger.handlers[:] = [handler]
    logger.setLevel(level)
    logger.propagate = False


def get_logger() -> logging.Logger:
    return logging.getLogger(LOGGER_NAME)


def log_event(event: str, level: int = logging.INFO, **fields: Any) -> None:
    # os identificadores são lidos agora, no contexto de quem registra (não na hora de formatar)
    context = {"run_id": _run_id.get(), "document_id": _document_id.get()}
    get_logger().log(level, event, extra={"fields": {**context, **fields}})


def new_run_id() -> str:
    return uuid.uuid4().hex[:12]


@contextmanager
def run_context(run_id: str) -> Iterator[None]:
    token = _run_id.set(run_id)
    try:
        yield
    finally:
        _run_id.reset(token)


@contextmanager
def document_context(document_id: str) -> Iterator[None]:
    token = _document_id.set(document_id)
    try:
        yield
    finally:
        _document_id.reset(token)


class StageTimer:
    """Mede o tempo de cada etapa; os tempos vão para o log e para as métricas do resultado."""

    def __init__(self) -> None:
        self.durations_ms: dict[str, float] = {}

    @contextmanager
    def stage(self, name: str, **fields: Any) -> Iterator[None]:
        start = time.perf_counter()
        status = "ok"
        try:
            yield
        except Exception:
            status = "error"
            raise
        finally:
            elapsed = round((time.perf_counter() - start) * 1000, 1)
            self.durations_ms[name] = round(self.durations_ms.get(name, 0.0) + elapsed, 1)
            log_event("stage_finished", stage=name, duration_ms=elapsed, status=status, **fields)
