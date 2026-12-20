# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Verificações de segurança feitas ANTES de qualquer parser tocar no arquivo."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

from ..core.config import Limits
from ..core.errors import InvalidDocumentError, LimitExceededError, UnsafePathError

PDF_SIGNATURE = b"%PDF-"
SIGNATURE_WINDOW = 1024  # a especificação tolera lixo antes do cabeçalho, até 1 KB
ALLOWED_SUFFIXES = {".pdf"}


@dataclass(frozen=True)
class VerifiedFile:
    path: Path
    size: int
    sha256: str

    @property
    def document_id(self) -> str:
        return self.sha256[:16]


def resolve_inside(candidate: Path, base_dir: Path | None) -> Path:
    """Resolve o caminho e garante que é um arquivo comum dentro de ``base_dir`` (se dado)."""
    if candidate.is_symlink():
        raise UnsafePathError(f"Links simbólicos não são aceitos: {candidate.name}")
    resolved = candidate.resolve(strict=False)
    if base_dir is not None and not resolved.is_relative_to(base_dir.resolve()):
        raise UnsafePathError(f"Arquivo fora da pasta de entrada: {candidate.name}")
    if not resolved.is_file():
        raise UnsafePathError(f"Não é um arquivo comum: {candidate.name}")
    return resolved


def verify_file(path: Path, limits: Limits, base_dir: Path | None = None) -> VerifiedFile:
    """Extensão, tamanho e assinatura binária. O tipo vem da assinatura, não do nome."""
    resolved = resolve_inside(path, base_dir)
    if resolved.suffix.lower() not in ALLOWED_SUFFIXES:
        raise InvalidDocumentError(f"Extensão não aceita: {resolved.suffix or '(nenhuma)'}")
    size = resolved.stat().st_size
    if size == 0:
        raise InvalidDocumentError("Arquivo vazio")
    if size > limits.max_file_bytes:
        raise LimitExceededError(f"Arquivo com {size} bytes; o limite é {limits.max_file_bytes}")
    digest = hashlib.sha256()
    with resolved.open("rb") as handle:
        head = handle.read(SIGNATURE_WINDOW)
        if PDF_SIGNATURE not in head:
            raise InvalidDocumentError("O conteúdo não é PDF (assinatura %PDF- ausente)")
        digest.update(head)
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return VerifiedFile(resolved, size, digest.hexdigest())
