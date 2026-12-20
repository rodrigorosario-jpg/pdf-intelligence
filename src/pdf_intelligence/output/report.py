# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Relatório de texto da comparação entre a leitura por layout e a leitura por IA."""

from __future__ import annotations

from collections import Counter

from ..core.contract import ExtractionResult, IssueCode, PriceItem

LLM_FAILURE = "Leitura por IA falhou"
AGREE, DISAGREE, LAYOUT_ONLY, LLM_ONLY = "concordam", "divergem", "só layout", "só IA"


def _verdict(item: PriceItem) -> str:
    codes = {i.code for i in item.issues}
    if IssueCode.EXTRACTORS_DISAGREE in codes:
        return DISAGREE
    if IssueCode.SINGLE_EXTRACTOR_ONLY in codes:
        source = item.price.source
        return LLM_ONLY if source and source.extractor.startswith("llm") else LAYOUT_ONLY
    return AGREE


def compare_report(result: ExtractionResult, provider: str, seconds: float) -> str:
    """Tabela por página: quantos itens as duas leituras acharam iguais, diferentes ou sozinhas."""
    columns = (AGREE, DISAGREE, LAYOUT_ONLY, LLM_ONLY)
    llm_failures = [
        i for i in result.issues if i.code is IssueCode.PAGE_FAILED and i.message.startswith(LLM_FAILURE)
    ]
    failed = {i.page for i in llm_failures if i.page}
    per_page: dict[int, Counter[str]] = {p.number: Counter() for p in result.pages}
    for item in result.items:
        page = item.price.source.page if item.price.source else 0
        verdict = LAYOUT_ONLY if page in failed else _verdict(item)  # sem a IA, nada a comparar
        per_page.setdefault(page, Counter())[verdict] += 1
    lines = [
        f"{result.document.file_name}: leitura por layout x {provider}, {seconds:.1f} s",
        "",
        f"{'página':>6} | " + " | ".join(f"{c:>9}" for c in columns) + " | IA",
    ]
    total: Counter[str] = Counter()
    for page in sorted(per_page):
        counts = per_page[page]
        total.update(counts)
        status = "falhou" if page in failed else "ok"
        lines.append(f"{page:>6} | " + " | ".join(f"{counts[c]:>9}" for c in columns) + f" | {status}")
    lines.append(f"{'total':>6} | " + " | ".join(f"{total[c]:>9}" for c in columns) + " |")
    disagreements = [
        f"  p.{m.page or '?'} {i.product_code.value or i.product_name.value} "
        f"({i.variation_label}): {m.message}"
        for i in result.items
        for m in i.issues
        if m.code is IssueCode.EXTRACTORS_DISAGREE
    ]
    if disagreements:
        lines += ["", "Divergências (vão para a conferência):", *disagreements]
    for page in sorted(failed):
        reasons = [i.message for i in llm_failures if i.page == page]
        lines.append(f"  p.{page}: {'; '.join(reasons)}")
    return "\n".join(lines)
