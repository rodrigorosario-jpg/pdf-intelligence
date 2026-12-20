# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
import json
from decimal import Decimal
from pathlib import Path

import pytest
from pydantic import ValidationError

from pdf_intelligence.core.config import ConfigurationError, load_settings
from pdf_intelligence.core.contract import CONTRACT_VERSION, FieldValue, Origin, Source
from pdf_intelligence.output.writers import json_schema


def test_not_found_has_no_value() -> None:
    field = FieldValue[str].not_found()
    assert field.value is None and field.origin is Origin.NOT_FOUND


def test_contract_rejects_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        Source(page=1, extractor="layout", unknown="x")  # type: ignore[call-arg]


def test_evidence_is_bounded() -> None:
    with pytest.raises(ValidationError):
        Source(page=1, extractor="layout", evidence="x" * 201)


def test_price_is_decimal_in_json() -> None:
    field = FieldValue[Decimal](value=Decimal("12950.00"), raw="12.950,00", origin=Origin.NORMALIZED)
    assert json.loads(field.model_dump_json())["value"] == "12950.00"


def test_schema_has_version_and_required_parts() -> None:
    schema = json_schema()
    assert {"contract_version", "document", "items", "unresolved", "issues", "metrics"} <= set(
        schema["properties"]
    )
    assert CONTRACT_VERSION.count(".") == 2


def test_committed_schema_is_up_to_date() -> None:
    committed = Path(__file__).resolve().parents[2] / "docs/schema/extraction_result.schema.json"
    assert json.loads(committed.read_text(encoding="utf-8")) == json_schema(), "rode: pdf-intel esquema"


def test_env_overrides_config() -> None:
    settings = load_settings(environ={"PDFI_LIMITS__MAX_PAGES": "7"})
    assert settings.limits.max_pages == 7


def test_invalid_config_is_reported(tmp_path: Path) -> None:
    bad = tmp_path / "bad.toml"
    bad.write_text("[limits]\nmax_pages = -1\n", encoding="utf-8")
    with pytest.raises(ConfigurationError):
        load_settings(bad, environ={})


def test_broken_toml_is_reported(tmp_path: Path) -> None:
    bad = tmp_path / "bad.toml"
    bad.write_text("[limits\n", encoding="utf-8")
    with pytest.raises(ConfigurationError):
        load_settings(bad, environ={})
