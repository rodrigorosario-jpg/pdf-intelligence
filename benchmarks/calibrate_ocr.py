# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Calibra o limiar de confiança do OCR (validation.ocr_min_confidence) com evidência.

Para cada item lido por OCR nos documentos escaneados do benchmark, compara com o gabarito
(preço certo ou errado) e guarda a menor confiança do OCR entre os campos do item
(preço, nome, código, variação). Para cada limiar candidato,
mede: quantos itens ERRADOS iriam para conferência (o que importa) e quantos itens CERTOS
iriam junto (custo de conferência). Grava benchmarks/reports/calibracao_ocr.md.

Uso: python benchmarks/calibrate_ocr.py
"""

from __future__ import annotations

import json

from evaluate import DATASETS, REPORTS, key, same_price
from pdf_intelligence.core.config import load_settings
from pdf_intelligence.pipeline import build_pipeline

THRESHOLDS = [0.3, 0.4, 0.5, 0.6, 0.7, 0.75, 0.8, 0.85, 0.9, 0.93, 0.95]


def collect() -> list[tuple[float, bool]]:
    pipeline = build_pipeline(load_settings(), use_llm=False)
    samples: list[tuple[float, bool]] = []
    for folder in DATASETS:
        for gt_path in sorted(folder.glob("*.json")):
            gt = json.loads(gt_path.read_text(encoding="utf-8"))
            result = pipeline.process(gt_path.with_suffix(".pdf"))
            ocr_pages = {p.number for p in result.pages if "ocr" in p.extractors}
            if not ocr_pages:
                continue
            truth = {key(g): g for g in gt["items"]}
            for item in result.items:
                confs = [f.confidence for f in (item.price, item.product_name, item.product_code)]
                confs += [v.value.confidence for v in item.variation]
                known = [c for c in confs if c is not None]
                if not known:
                    continue
                predicted = {
                    "product_name": item.product_name.value or "",
                    "variation": [v.value.value or "" for v in item.variation],
                    "valid_from": None,
                }
                g = truth.get(key(predicted))
                correct = g is not None and same_price(
                    g["price"], None if item.price.value is None else str(item.price.value)
                )
                samples.append((min(known), correct))
    return samples


def main() -> None:
    samples = collect()
    wrong = [c for c, ok in samples if not ok]
    right = [c for c, ok in samples if ok]
    lines = [
        "# Calibração do limiar de confiança do OCR",
        "",
        f"Itens lidos por OCR: {len(samples)} ({len(right)} certos, "
        f"{len(wrong)} errados ou sem par no gabarito).",
        "",
        "| limiar | errados pegos | certos mandados à conferência |",
        "|---|---|---|",
    ]
    for t in THRESHOLDS:
        caught = sum(1 for c in wrong if c < t)
        extra = sum(1 for c in right if c < t)
        lines.append(f"| {t:.2f} | {caught}/{len(wrong)} | {extra}/{len(right)} |")
    out = REPORTS / "calibracao_ocr.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
