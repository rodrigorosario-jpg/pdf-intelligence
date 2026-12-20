# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Contrato de saída, independente do layout do documento.

Versionado por ``CONTRACT_VERSION`` (SemVer): campo novo opcional = minor; mudança de
significado ou remoção = major. O JSON Schema gerado fica em ``docs/schema/``.

Cada valor é um ``FieldValue`` que diz de onde ele veio (``Origin``):
- EXTRACTED: lido do documento como está (ex.: texto "Sofá Aurora").
- NORMALIZED: lido e convertido para o tipo canônico (ex.: "12.950,00" -> 12950.00).
- INFERRED: deduzido de outra parte do documento (ex.: nome herdado da linha de cima,
  preço trocado pelo quadro de correções). Sempre leva evidência.
- NOT_FOUND: o documento não traz essa informação. ``value`` fica vazio; nunca inventamos.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

CONTRACT_VERSION = "1.0.0"
MAX_EVIDENCE_CHARS = 200

T = TypeVar("T")


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Origin(StrEnum):
    EXTRACTED = "extracted"
    NORMALIZED = "normalized"
    INFERRED = "inferred"
    NOT_FOUND = "not_found"


class Availability(StrEnum):
    PRICED = "priced"
    ON_REQUEST = "on_request"  # "sob consulta"
    UNAVAILABLE = "unavailable"  # "—" na célula
    UNREADABLE = "unreadable"  # havia algo, mas não deu para ler como preço


class ValidationStatus(StrEnum):
    VALID = "valid"
    NEEDS_REVIEW = "needs_review"


class Severity(StrEnum):
    INFO = "info"
    WARNING = "warning"  # vai para conferência humana
    ERROR = "error"  # página ou documento com falha


class PageKind(StrEnum):
    NATIVE_TEXT = "native_text"
    SCANNED = "scanned"
    MIXED = "mixed"
    BROKEN_TEXT = "broken_text"
    EMPTY = "empty"


class IssueCode(StrEnum):
    PRICE_OUTLIER = "price_outlier"
    PRICE_AMBIGUOUS_FORMAT = "price_ambiguous_format"
    PRICE_WITHOUT_CENTS = "price_without_cents"
    PRICE_UNREADABLE = "price_unreadable"
    LOW_OCR_CONFIDENCE = "low_ocr_confidence"
    CORRECTION_APPLIED = "correction_applied"
    CORRECTION_NOT_MATCHED = "correction_not_matched"
    PROMOTION = "promotion"
    DISCONTINUED = "discontinued"
    DUPLICATE_ITEM = "duplicate_item"
    EXTRACTORS_DISAGREE = "extractors_disagree"
    SINGLE_EXTRACTOR_ONLY = "single_extractor_only"
    CHANGE_VS_PREVIOUS = "change_vs_previous"  # reservado: comparação com a tabela anterior (ainda não)
    INHERITED_PRODUCT = "inherited_product"
    UNASSIGNED_VALUE = "unassigned_value"
    PAGE_FAILED = "page_failed"
    PAGE_WITHOUT_ITEMS = "page_without_items"
    INVALID_DATE = "invalid_date"  # reservado


class Source(_Model):
    page: int = Field(ge=1)
    extractor: str
    bbox: tuple[float, float, float, float] | None = Field(
        None, description="x0, top, x1, bottom em pontos do PDF"
    )
    evidence: str | None = Field(None, max_length=MAX_EVIDENCE_CHARS)


class FieldValue(_Model, Generic[T]):
    value: T | None = None
    raw: str | None = Field(None, description="Texto como estava no documento")
    origin: Origin
    confidence: float | None = Field(None, ge=0, le=1)
    source: Source | None = None

    @classmethod
    def not_found(cls) -> FieldValue[T]:
        return cls(origin=Origin.NOT_FOUND)


class Issue(_Model):
    code: IssueCode
    severity: Severity
    message: str
    page: int | None = None


class VariationAttribute(_Model):
    name: str = Field(description="Nome da dimensão, como no documento (ex.: 'Grade 2', 'Acabamento')")
    value: FieldValue[str]


class PriceItem(_Model):
    item_id: str
    product_code: FieldValue[str]
    product_name: FieldValue[str]
    product_description: FieldValue[str]
    variation: list[VariationAttribute]
    variation_label: str = Field(description="Variações juntas, para leitura humana")
    dimensions: FieldValue[str]
    price: FieldValue[Decimal]
    currency: str = "BRL"
    availability: Availability
    valid_from: FieldValue[date]
    valid_until: FieldValue[date]
    validation_status: ValidationStatus
    issues: list[Issue] = Field(default_factory=list)


class UnresolvedValue(_Model):
    """Valor com cara de preço que nenhuma linha usou: em vez de sumir, vira pendência."""

    text: str = Field(max_length=MAX_EVIDENCE_CHARS)
    page: int
    bbox: tuple[float, float, float, float] | None = None
    reason: str


class PageReport(_Model):
    number: int
    kind: PageKind
    extractors: list[str]
    items: int
    duration_ms: float


class DocumentInfo(_Model):
    document_id: str = Field(description="Primeiros 16 caracteres do SHA-256 do arquivo")
    file_name: str
    sha256: str
    page_count: int
    supplier: FieldValue[str]
    table_number: FieldValue[str]
    effective_date: FieldValue[date]
    conditions: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class Metrics(_Model):
    items: int
    valid: int
    needs_review: int
    without_price: int
    unresolved_values: int
    duration_ms: dict[str, float]


class ExtractionResult(_Model):
    contract_version: str = CONTRACT_VERSION
    run_id: str
    generated_at: datetime
    document: DocumentInfo
    pages: list[PageReport]
    items: list[PriceItem]
    unresolved: list[UnresolvedValue]
    issues: list[Issue]
    metrics: Metrics


class FailedDocument(_Model):
    """Registro de um documento que não pôde ser processado (o lote continua)."""

    contract_version: str = CONTRACT_VERSION
    run_id: str
    file_name: str
    error_type: str
    message: str
