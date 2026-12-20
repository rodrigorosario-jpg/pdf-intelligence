# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Exceções do domínio.

Regra: uma exceção que não herda de ``RecoverableError`` encerra o documento atual,
mas nunca o lote inteiro (ver ``pipeline.process_batch``).
"""

from __future__ import annotations


class PdfIntelligenceError(Exception):
    """Base de todas as exceções do projeto."""


class InvalidDocumentError(PdfIntelligenceError):
    """O arquivo não é um PDF válido, está criptografado ou corrompido. Não adianta tentar de novo."""


class LimitExceededError(InvalidDocumentError):
    """O arquivo passa de algum limite de segurança (tamanho, páginas, pixels)."""


class UnsafePathError(InvalidDocumentError):
    """O caminho aponta para fora da pasta permitida ou não é um arquivo comum."""


class ConfigurationError(PdfIntelligenceError):
    """Configuração inválida ou dependência externa ausente (ex.: tesseract)."""


class RecoverableError(PdfIntelligenceError):
    """Falha que afeta só uma etapa ou página; o documento segue com um aviso."""


class OcrError(RecoverableError):
    """O OCR falhou ou passou do tempo numa página."""


class LlmError(RecoverableError):
    """A leitura com IA falhou numa página (recusa, resposta incompleta, erro de API)."""


class TransientLlmError(LlmError):
    """Falha passageira da API (rede, limite de taxa, 5xx). Pode ser tentada de novo."""
