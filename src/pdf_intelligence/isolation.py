"""Um processo por documento, com limite de tempo e de memória.

Para lotes de origem desconhecida: um PDF feito para travar o parser ou estourar a memória
derruba só o processo filho dele. O pai espera até ``max_document_seconds``; passou disso,
mata o filho e registra a falha. A memória é limitada com RLIMIT_AS (Linux/macOS).
"""

from __future__ import annotations

import multiprocessing
import os
from multiprocessing.connection import Connection
from pathlib import Path

from .core.config import Settings, load_settings
from .core.contract import ExtractionResult, FailedDocument
from .core.errors import PdfIntelligenceError
from .core.observability import configure_logging

JOIN_SECONDS = 5
BYTES_PER_MB = 1024 * 1024


def _limit_memory(megabytes: int) -> None:
    try:
        import resource
    except ImportError:  # Windows: sem RLIMIT; vale só o limite de tempo
        return
    limit = megabytes * BYTES_PER_MB
    resource.setrlimit(resource.RLIMIT_AS, (limit, limit))


def _child(
    conn: Connection,
    path: Path,
    base_dir: Path | None,
    config_file: Path | None,
    vocabulary_file: Path | None,
    use_llm: bool | None,
    run_id: str,
    log_level: str,
) -> None:
    from .pipeline import build_pipeline

    configure_logging(log_level)
    # vários documentos em paralelo: cada tesseract usa uma thread só, senão eles disputam a CPU
    os.environ.setdefault("OMP_THREAD_LIMIT", "1")
    try:
        settings = load_settings(config_file, vocabulary_file)
        _limit_memory(settings.limits.max_memory_mb)
        result = build_pipeline(settings, use_llm).process(path, base_dir, run_id)
        conn.send(("ok", result.model_dump_json()))
    except PdfIntelligenceError as exc:
        conn.send(("error", type(exc).__name__, str(exc)[:300]))
    except MemoryError:
        conn.send(("error", "LimitExceededError", "O documento passou do limite de memória"))
    finally:
        conn.close()


def run_isolated(
    path: Path,
    settings: Settings,
    run_id: str,
    base_dir: Path | None = None,
    config_file: Path | None = None,
    vocabulary_file: Path | None = None,
    use_llm: bool | None = None,
    log_level: str = "INFO",
) -> ExtractionResult | FailedDocument:
    ctx = multiprocessing.get_context("spawn")
    parent, child = ctx.Pipe(duplex=False)
    proc = ctx.Process(
        target=_child,
        args=(child, path, base_dir, config_file, vocabulary_file, use_llm, run_id, log_level),
        daemon=True,
    )
    proc.start()
    child.close()

    def failed(error_type: str, message: str) -> FailedDocument:
        return FailedDocument(run_id=run_id, file_name=path.name, error_type=error_type, message=message)

    try:
        if not parent.poll(settings.limits.max_document_seconds):
            proc.kill()
            return failed("LimitExceededError", f"Passou de {settings.limits.max_document_seconds}s")
        message = parent.recv()
    except EOFError:
        return failed(
            "ProcessCrashed", f"O processo do documento terminou sem resposta (código {proc.exitcode})"
        )
    finally:
        proc.join(JOIN_SECONDS)
        if proc.is_alive():
            proc.kill()
        parent.close()
    if message[0] == "ok":
        return ExtractionResult.model_validate_json(message[1])
    return failed(message[1], message[2])
