# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Linha de comando.

    pdf-intel extrair tabela.pdf --saida out/
    pdf-intel lote pasta_de_pdfs/ --saida out/ --isolar --processos 4
    pdf-intel extrair tabela.pdf --ia gemini          # segunda leitura com o Gemini
    pdf-intel comparar tabela.pdf --ia gemini         # as duas leituras lado a lado, página a página
    pdf-intel esquema --saida docs/schema/extraction_result.schema.json

Credenciais: ANTHROPIC_API_KEY ou GEMINI_API_KEY no ambiente ou num arquivo .env na pasta atual.

Códigos de saída: 0 ok; 1 algum documento falhou; 2 configuração inválida;
3 documento lido, mas nenhum item encontrado (não é sucesso silencioso).
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .core.config import LlmMode, LlmProvider, Settings, load_env_file, load_settings
from .core.contract import ExtractionResult, FailedDocument
from .core.errors import ConfigurationError, PdfIntelligenceError
from .core.observability import configure_logging, log_event, new_run_id, run_context
from .isolation import run_isolated
from .output.report import compare_report
from .output.writers import write_json, write_schema, write_xlsx
from .pipeline import build_pipeline

EXIT_OK, EXIT_FAILED, EXIT_CONFIG, EXIT_EMPTY = 0, 1, 2, 3


def _provider(value: str) -> str:
    if value and value not in {p.value for p in LlmProvider}:
        raise argparse.ArgumentTypeError(f"use claude ou gemini, não '{value}'")
    return value


def _with_llm(settings: Settings, provider: str | None, mode: LlmMode | None = None) -> Settings:
    """Aplica as escolhas da linha de comando sobre a configuração carregada."""
    if provider is None and mode is None:
        return settings
    update: dict[str, object] = {"enabled": True}
    if provider:
        update["provider"] = LlmProvider(provider)
    if mode is not None:
        update["mode"] = mode
    return settings.model_copy(update={"llm": settings.llm.model_copy(update=update)})


def _parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--config", type=Path, help="arquivo TOML com limites e parâmetros")
    common.add_argument("--vocabulario", type=Path, help="arquivo TOML com o vocabulário")
    common.add_argument("--log", default="INFO", choices=["DEBUG", "INFO", "WARNING", "ERROR"])
    parser = argparse.ArgumentParser(prog="pdf-intel", description="Extrai tabelas de preço de PDFs.")
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("extrair", help="processa um PDF", parents=[common])
    one.add_argument("arquivo", type=Path)
    batch = sub.add_parser("lote", help="processa todos os PDFs de uma pasta", parents=[common])
    batch.add_argument("pasta", type=Path)
    batch.add_argument(
        "--isolar", action="store_true", help="um processo por documento, com limite de tempo e memória"
    )
    batch.add_argument("--processos", type=int, default=1)
    compare = sub.add_parser(
        "comparar",
        help="lê com o layout e com a IA em todas as páginas e mostra onde divergem",
        parents=[common],
    )
    compare.add_argument("arquivo", type=Path)
    for p in (one, batch, compare):
        p.add_argument("--saida", type=Path, default=Path("saida"))
        p.add_argument(
            "--ia",
            nargs="?",
            const="",
            default=None,
            type=_provider,
            metavar="{claude,gemini}",
            help="liga a segunda leitura com IA (sem valor: o provedor da configuração)",
        )
        p.add_argument("--sem-planilha", action="store_true")
    schema = sub.add_parser("esquema", help="grava o JSON Schema do contrato", parents=[common])
    schema.add_argument("--saida", type=Path, default=Path("docs/schema/extraction_result.schema.json"))
    return parser


def _write(result: ExtractionResult, out: Path, spreadsheet: bool) -> None:
    out.mkdir(parents=True, exist_ok=True)
    stem = Path(result.document.file_name).stem
    write_json(result, out / f"{stem}.json")
    if spreadsheet:
        write_xlsx(result, out / f"{stem}.xlsx")


def _summary(result: ExtractionResult) -> str:
    m = result.metrics
    return (
        f"{result.document.file_name}: {m.items} itens, {m.valid} OK, {m.needs_review} para conferir, "
        f"{m.unresolved_values} valores sem item"
    )


def _extract(args: argparse.Namespace, settings: Settings) -> int:
    result = build_pipeline(settings).process(args.arquivo)
    _write(result, args.saida, not args.sem_planilha)
    print(_summary(result))
    return EXIT_OK if result.items else EXIT_EMPTY


def _compare(args: argparse.Namespace, settings: Settings) -> int:
    start = time.perf_counter()
    result = build_pipeline(settings).process(args.arquivo)
    seconds = time.perf_counter() - start
    _write(result, args.saida, not args.sem_planilha)
    print(compare_report(result, settings.llm.provider.value, seconds))
    return EXIT_OK if result.items else EXIT_EMPTY


def _batch(args: argparse.Namespace, settings: Settings) -> int:
    base = args.pasta.resolve()
    paths = sorted(p for p in args.pasta.iterdir() if p.suffix.lower() == ".pdf")
    run = new_run_id()
    outcomes: list[ExtractionResult | FailedDocument]
    with run_context(run):
        if args.isolar:

            def job(path: Path) -> ExtractionResult | FailedDocument:
                return run_isolated(path, settings, run, base, args.log)

            with ThreadPoolExecutor(max_workers=max(1, args.processos)) as pool:
                outcomes = list(pool.map(job, paths))
        else:
            batch = build_pipeline(settings).process_batch(paths, base)
            outcomes = [*batch.results, *batch.failures]
    failures = [o for o in outcomes if isinstance(o, FailedDocument)]
    for outcome in outcomes:
        if isinstance(outcome, ExtractionResult):
            _write(outcome, args.saida, not args.sem_planilha)
            print(_summary(outcome))
    args.saida.mkdir(parents=True, exist_ok=True)
    (args.saida / "falhas.json").write_text(
        json.dumps([f.model_dump() for f in failures], ensure_ascii=False, indent=2), encoding="utf-8"
    )
    for f in failures:
        print(f"{f.file_name}: FALHOU ({f.error_type}) {f.message}", file=sys.stderr)
    log_event("batch_finished", documents=len(paths), failed=len(failures))
    return EXIT_FAILED if failures else EXIT_OK


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    configure_logging(args.log)
    if args.command == "esquema":
        args.saida.parent.mkdir(parents=True, exist_ok=True)
        write_schema(args.saida)
        return EXIT_OK
    loaded = load_env_file(Path(".env"))
    if loaded:
        log_event("env_file_loaded", variables=loaded)
    try:
        settings = load_settings(args.config, args.vocabulario)
        if args.command == "comparar":
            return _compare(args, _with_llm(settings, args.ia or "", LlmMode.ALWAYS))
        settings = _with_llm(settings, args.ia)
        return _extract(args, settings) if args.command == "extrair" else _batch(args, settings)
    except ConfigurationError as exc:
        print(f"Configuração: {exc}", file=sys.stderr)
        return EXIT_CONFIG
    except PdfIntelligenceError as exc:
        print(f"Falhou ({type(exc).__name__}): {exc}", file=sys.stderr)
        return EXIT_FAILED


if __name__ == "__main__":
    sys.exit(main())
