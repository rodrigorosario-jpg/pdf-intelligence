# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Mede a extração contra o gabarito e gera o relatório do benchmark.

Uso:
    python benchmarks/evaluate.py --engine new        # solução atual (pdf_intelligence)
    python benchmarks/evaluate.py --engine baseline --baseline-repo ../repo   # protótipo antigo

Como uma linha é casada com o gabarito: pela chave (nome do produto, conjunto de valores
da variação, início de vigência), tudo normalizado (sem acento, minúsculas, sem pontuação).
O código do produto é avaliado como campo, não como chave, porque há tabelas sem código.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
import time
import unicodedata
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
# A amostra real do case não é versionada; entra na avaliação só se estiver na pasta privada (ignorada).
DATASETS = [ROOT / "benchmarks/datasets/generated", ROOT / "benchmarks/datasets/privado"]
REPORTS = ROOT / "benchmarks/reports"


def norm(text: str | None) -> str:
    if not text:
        return ""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().casefold()
    return re.sub(r"[^a-z0-9]+", "", text)


def key(item: dict[str, Any]) -> tuple[str, frozenset[str], str]:
    variation = frozenset(norm(v) for v in item.get("variation") or [] if norm(v))
    return norm(item["product_name"]), variation, item.get("valid_from") or ""


def same_price(a: str | None, b: str | None) -> bool:
    if a is None or b is None:
        return a is None and b is None
    return Decimal(a) == Decimal(b)


@dataclass
class DocScore:
    doc_id: str
    split: str
    doc_type: str
    complexity: str
    gt: int = 0
    predicted: int = 0
    matched: int = 0
    price_correct: int = 0
    availability_correct: int = 0
    code_total: int = 0
    code_correct: int = 0
    dims_total: int = 0
    dims_correct: int = 0
    validity_total: int = 0
    validity_correct: int = 0
    wrong_values: int = 0  # casadas com preço ou disponibilidade errados
    spurious: int = 0  # linhas que não existem no gabarito
    silent_errors: int = 0  # erradas ou falsas E marcadas como válidas
    flagged: int = 0
    traps: int = 0
    traps_flagged: int = 0
    seconds: float = 0.0
    crashed: bool = False
    error: str = ""
    misses: list[str] = field(default_factory=list)


def score_document(gt_doc: dict[str, Any], predicted: list[dict[str, Any]]) -> DocScore:
    s = DocScore(gt_doc["doc_id"], gt_doc["split"], gt_doc["doc_type"], gt_doc["complexity"])
    gt_items = gt_doc["items"]
    s.gt, s.predicted = len(gt_items), len(predicted)
    s.flagged = sum(1 for p in predicted if p["needs_review"])
    pool: dict[tuple[str, frozenset[str], str], list[dict[str, Any]]] = defaultdict(list)
    for p in predicted:
        pool[key(p)].append(p)
    for g in gt_items:
        candidates = pool.get(key(g))
        s.traps += int(g.get("expect_review", False))
        if not candidates:
            s.misses.append(f"{g['product_name']} | {' · '.join(g['variation'])}")
            continue
        p = candidates.pop(0)
        s.matched += 1
        ok_price = same_price(g["price"], p["price"])
        ok_avail = g["availability"] == p["availability"]
        s.price_correct += ok_price
        s.availability_correct += ok_avail
        if not (ok_price and ok_avail):
            s.wrong_values += 1
            s.silent_errors += int(not p["needs_review"])
        if g.get("expect_review"):
            s.traps_flagged += int(p["needs_review"])
        if g.get("product_code"):
            s.code_total += 1
            s.code_correct += int(norm(g["product_code"]) == norm(p.get("product_code")))
        if g.get("dimensions"):
            s.dims_total += 1
            s.dims_correct += int(norm(g["dimensions"]) == norm(p.get("dimensions")))
        for k in ("valid_until", "valid_from"):
            if g.get(k):
                s.validity_total += 1
                s.validity_correct += int(g[k] == p.get(k))
    leftovers = [p for ps in pool.values() for p in ps]
    s.spurious = len(leftovers)
    s.silent_errors += sum(1 for p in leftovers if not p["needs_review"])
    return s


def ratio(a: float, b: float) -> float | None:
    return round(a / b, 4) if b else None


def aggregate(scores: list[DocScore]) -> dict[str, Any]:
    tot: dict[str, float] = defaultdict(float)
    for s in scores:
        for k, v in vars(s).items():
            if isinstance(v, bool):
                tot[k] += int(v)
            elif isinstance(v, int | float):
                tot[k] += v
    precision = ratio(tot["matched"], tot["predicted"])
    recall = ratio(tot["matched"], tot["gt"])
    f1 = round(2 * precision * recall / (precision + recall), 4) if precision and recall else 0.0
    return {
        "documents": len(scores),
        "crashed": int(tot["crashed"]),
        "gt_items": int(tot["gt"]),
        "predicted_items": int(tot["predicted"]),
        "item_precision": precision,
        "item_recall": recall,
        "item_f1": f1,
        "price_accuracy_on_matched": ratio(tot["price_correct"], tot["matched"]),
        "price_correct_over_gt": ratio(tot["price_correct"], tot["gt"]),
        "availability_accuracy": ratio(tot["availability_correct"], tot["matched"]),
        "code_accuracy": ratio(tot["code_correct"], tot["code_total"]),
        "dimensions_accuracy": ratio(tot["dims_correct"], tot["dims_total"]),
        "validity_accuracy": ratio(tot["validity_correct"], tot["validity_total"]),
        "not_identified_rate": ratio(tot["gt"] - tot["matched"], tot["gt"]),
        "incorrect_rate": ratio(tot["wrong_values"] + tot["spurious"], tot["predicted"]),
        "silent_error_rate": ratio(tot["silent_errors"], tot["predicted"]),
        "review_rate": ratio(tot["flagged"], tot["predicted"]),
        "trap_review_recall": ratio(tot["traps_flagged"], tot["traps"]),
        "seconds_per_document": round(tot["seconds"] / len(scores), 3) if scores else None,
    }


def group(scores: list[DocScore], attr: str) -> dict[str, dict[str, Any]]:
    buckets: dict[str, list[DocScore]] = defaultdict(list)
    for s in scores:
        buckets[getattr(s, attr)].append(s)
    return {k: aggregate(v) for k, v in sorted(buckets.items())}


# ----------------------------------------------------------------------------- motores


def run_new(pdf: Path, provider: str | None = None) -> list[dict[str, Any]]:
    from pdf_intelligence.core.config import LlmMode, LlmProvider, load_settings
    from pdf_intelligence.pipeline import build_pipeline

    settings = load_settings()
    if provider:  # leitura com IA em todas as páginas, para medir a IA contra o gabarito
        llm = settings.llm.model_copy(
            update={"enabled": True, "provider": LlmProvider(provider), "mode": LlmMode.ALWAYS}
        )
        settings = settings.model_copy(update={"llm": llm})
    result = build_pipeline(settings).process(pdf)
    out = []
    for it in result.items:
        out.append(
            {
                "product_code": it.product_code.value,
                "product_name": it.product_name.value or "",
                "variation": [a.value.value or "" for a in it.variation],
                "dimensions": it.dimensions.value,
                "price": None if it.price.value is None else str(it.price.value),
                "availability": it.availability.value,
                "valid_from": it.valid_from.value.isoformat() if it.valid_from.value else None,
                "valid_until": it.valid_until.value.isoformat() if it.valid_until.value else None,
                "needs_review": it.validation_status.value == "needs_review",
            }
        )
    return out


def make_baseline(repo: Path) -> Callable[[Path], list[dict[str, Any]]]:
    status_map = {
        "OK": "priced",
        "Revisar": "priced",
        "Sob consulta": "on_request",
        "Indisponível": "unavailable",
    }

    def run(pdf: Path) -> list[dict[str, Any]]:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "r.xlsx"
            proc = subprocess.run(
                [sys.executable, "extrair.py", str(pdf), "--saida", str(out)],
                cwd=repo,
                capture_output=True,
                text=True,
                timeout=300,
                check=False,
            )
            if proc.returncode != 0:
                raise RuntimeError(proc.stderr.strip().splitlines()[-1] if proc.stderr else "falhou")
            data = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
        return [
            {
                "product_code": i["codigo"],
                "product_name": i["produto"],
                "variation": [p for p in i["variacao"].split(" · ") if p],
                "dimensions": None,
                "price": None if i["preco"] is None else f"{i['preco']:.2f}",
                "availability": "priced"
                if i["preco"] is not None
                else status_map.get(i["status"], "unreadable"),
                "valid_from": i["valido_de"],
                "valid_until": i["valido_ate"],
                "needs_review": i["status"] == "Revisar",
            }
            for i in data["itens"]
        ]

    return run


def evaluate(engine: Callable[[Path], list[dict[str, Any]]], splits: set[str]) -> list[DocScore]:
    scores = []
    for folder in DATASETS:
        for gt_path in sorted(folder.glob("*.json")):
            gt_doc = json.loads(gt_path.read_text(encoding="utf-8"))
            if gt_doc["split"] not in splits:
                continue
            start = time.perf_counter()
            try:
                predicted = engine(gt_path.with_suffix(".pdf"))
                s = score_document(gt_doc, predicted)
            except Exception as exc:  # noqa: BLE001 - o benchmark registra qualquer falha do motor
                s = DocScore(
                    gt_doc["doc_id"],
                    gt_doc["split"],
                    gt_doc["doc_type"],
                    gt_doc["complexity"],
                    gt=len(gt_doc["items"]),
                    crashed=True,
                    error=f"{type(exc).__name__}: {exc}",
                )
            s.seconds = round(time.perf_counter() - start, 3)
            scores.append(s)
    return scores


def render_markdown(name: str, scores: list[DocScore]) -> str:
    cols = [
        "documents",
        "crashed",
        "item_precision",
        "item_recall",
        "item_f1",
        "price_correct_over_gt",
        "not_identified_rate",
        "incorrect_rate",
        "silent_error_rate",
        "review_rate",
        "trap_review_recall",
        "seconds_per_document",
    ]
    lines = [
        f"# Benchmark: {name}",
        "",
        "## Por conjunto",
        "",
        "| conjunto | " + " | ".join(cols) + " |",
        "|" + "---|" * (len(cols) + 1),
    ]
    for k, agg in group(scores, "split").items():
        lines.append(f"| {k} | " + " | ".join(str(agg[c]) for c in cols) + " |")
    agg = aggregate(scores)
    lines.append("| **total** | " + " | ".join(str(agg[c]) for c in cols) + " |")
    for attr, title in (("doc_type", "Por tipo de documento"), ("complexity", "Por complexidade")):
        lines += [
            "",
            f"## {title}",
            "",
            "| grupo | " + " | ".join(cols) + " |",
            "|" + "---|" * (len(cols) + 1),
        ]
        for k, a in group(scores, attr).items():
            lines.append(f"| {k} | " + " | ".join(str(a[c]) for c in cols) + " |")
    lines += [
        "",
        "## Por documento",
        "",
        "| documento | GT | previstas | casadas | preço certo | falsas | "
        "erros silenciosos | tempo (s) | erro |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for s in scores:
        lines.append(
            f"| {s.doc_id} | {s.gt} | {s.predicted} | {s.matched} | {s.price_correct} | {s.spurious} | "
            f"{s.silent_errors} | {s.seconds} | {s.error[:80]} |"
        )
    return "\n".join(lines) + "\n"


# Métricas que não podem piorar (maior é melhor) e as que não podem subir.
HIGHER_IS_BETTER = ("item_f1", "price_correct_over_gt", "trap_review_recall", "code_accuracy")
LOWER_IS_BETTER = ("crashed", "silent_error_rate", "incorrect_rate")
TOLERANCE = 0.005  # absorve variação de OCR entre versões do Tesseract


def compare(reference: dict[str, float | None], current: dict[str, float | None]) -> list[str]:
    """Lista as métricas que pioraram além da tolerância.

    Uma métrica sem valor (ex.: recall de armadilhas num conjunto sem armadilhas) não entra na conta,
    a não ser que a referência tenha valor e a medição atual não.
    """
    worse = []
    for k in (*HIGHER_IS_BETTER, *LOWER_IS_BETTER):
        ref, cur = reference.get(k), current.get(k)
        if ref is None:
            continue
        higher = k in HIGHER_IS_BETTER
        if cur is None or (cur < ref - TOLERANCE if higher else cur > ref + TOLERANCE):
            worse.append(f"{k}: {ref} -> {cur}")
    return worse


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", choices=["new", "baseline"], default="new")
    parser.add_argument("--baseline-repo", type=Path)
    parser.add_argument("--splits", default="dev,real,holdout,holdout2")
    parser.add_argument("--name", default=None)
    parser.add_argument(
        "--ia", choices=["claude", "gemini"], help="liga a leitura com IA em todas as páginas (custa cota)"
    )
    parser.add_argument("--saida", type=Path, default=REPORTS, help="pasta dos relatórios")
    parser.add_argument("--comparar", type=Path, help="relatório JSON de referência; falha se piorar")
    args = parser.parse_args()
    if args.engine == "new":
        provider = args.ia

        def engine(pdf: Path) -> list[dict[str, Any]]:
            return run_new(pdf, provider)
    else:
        engine = make_baseline(args.baseline_repo)
    scores = evaluate(engine, set(args.splits.split(",")))
    name = args.name or args.engine
    out: Path = args.saida
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{name}.md").write_text(render_markdown(name, scores), encoding="utf-8")
    payload = {
        "total": aggregate(scores),
        "by_split": group(scores, "split"),
        "by_type": group(scores, "doc_type"),
        "by_complexity": group(scores, "complexity"),
        "documents": [vars(s) for s in scores],
    }
    (out / f"{name}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(payload["by_split"], indent=1))
    print(json.dumps(payload["total"], indent=1))
    if args.comparar:
        reference = json.loads(args.comparar.read_text(encoding="utf-8"))
        # Compara por conjunto: sem a amostra privada, o "real" simplesmente não entra na conta.
        regressions = [
            f"{split}: {line}"
            for split, current in payload["by_split"].items()
            if split in reference["by_split"]
            for line in compare(reference["by_split"][split], current)
        ]
        for line in regressions:
            print(f"REGRESSÃO: {line}")
        if regressions:
            raise SystemExit(1)
        print("sem regressão em relação a", args.comparar)


if __name__ == "__main__":
    main()
