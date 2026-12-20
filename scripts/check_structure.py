# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
"""Confere a estrutura do repositório e procura segredos antes do merge.

Roda no CI e localmente (`python scripts/check_structure.py`). Sai com código 1
se faltar arquivo obrigatório, se houver `.env` real versionável, se algum
arquivo de texto tiver cara de credencial, se a licença ou o cabeçalho de
licença dos arquivos Python faltar, se algum PDF estiver versionável ou se o
lock da imagem divergir do lock de desenvolvimento.
"""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REQUIRED = (
    "README.md",
    "CHANGELOG.md",
    "pyproject.toml",
    "requirements-lock.txt",
    "requirements-runtime.txt",
    ".dockerignore",
    ".env.example",
    ".gitignore",
    "Dockerfile",
    "docker-compose.yml",
    ".github/workflows/ci.yml",
    "docs/ARCHITECTURE.md",
    "docs/DATA_CONTRACT.md",
    "docs/PIPELINE.md",
    "docs/DECISIONS.md",
    "docs/TESTING.md",
    "docs/SECURITY.md",
    "docs/schema/extraction_result.schema.json",
    "src/pdf_intelligence/defaults/default.toml",
    "src/pdf_intelligence/defaults/vocabulary.toml",
    "benchmarks/generate_dataset.py",
    "benchmarks/evaluate.py",
    "LICENSE",
    "NOTICE",
    "AVALIACAO.md",
)

LICENSE_TITLE = "# PolyForm Strict License 1.0.0"
LICENSE_NOTICE = "Required Notice: Copyright (c) 2026 Rodrigo Rosario"
PY_HEADER = (
    "# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0",
    "# Copyright (c) 2026 Rodrigo Rosario",
)

SECRET_PATTERNS = (
    re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"AIza[0-9A-Za-z_\-]{35}"),  # chave de API do Google
    re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"(?im)^[ \t]*(?:ANTHROPIC|GEMINI|GOOGLE)_API_KEY[ \t]*=[ \t]*[^\s#]+"),
)

TEXT_SUFFIXES = {".py", ".md", ".toml", ".yml", ".yaml", ".json", ".txt", ".cfg", ".ini", ".example", ""}


def tracked_files() -> list[Path]:
    """Arquivos que o git versionaria (rastreados + novos não ignorados)."""
    try:
        out = subprocess.run(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return [p for p in ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]
    return [ROOT / line for line in out.splitlines() if line]


def license_problems() -> list[str]:
    license_file = ROOT / "LICENSE"
    if not license_file.is_file():
        return []  # já listado como arquivo obrigatório
    text = license_file.read_text(encoding="utf-8")
    return [f"LICENSE sem a linha {line!r}" for line in (LICENSE_TITLE, LICENSE_NOTICE) if line not in text]


PIN = re.compile(r"^([A-Za-z0-9_.\-]+)==([^\s;\\]+)", re.MULTILINE)


def lock_drift() -> list[str]:
    """O lock da imagem (com hashes) tem de usar as mesmas versões do lock de desenvolvimento."""
    full, runtime = ROOT / "requirements-lock.txt", ROOT / "requirements-runtime.txt"
    if not (full.is_file() and runtime.is_file()):
        return []
    pinned = {name.lower(): version for name, version in PIN.findall(full.read_text(encoding="utf-8"))}
    return [
        f"requirements-runtime.txt: {name}=={version}, mas o lock tem {pinned.get(name.lower())}"
        for name, version in PIN.findall(runtime.read_text(encoding="utf-8"))
        if pinned.get(name.lower()) != version
    ]


def header_problem(path: Path, rel: str) -> str | None:
    lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
    if lines and lines[0].startswith("#!"):
        lines = lines[1:]
    if tuple(lines[:2]) != PY_HEADER:
        return f"sem cabeçalho de licença: {rel}"
    return None


def main() -> int:
    problems: list[str] = [f"falta {name}" for name in REQUIRED if not (ROOT / name).is_file()]
    problems += license_problems()
    problems += lock_drift()
    files = tracked_files()
    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        if path.suffix.lower() == ".pdf":
            problems.append(f"PDF versionável (os de teste são gerados; amostras ficam em privado/): {rel}")
            continue
        if path.suffix == ".py" and path.is_file() and (problem := header_problem(path, rel)):
            problems.append(problem)
        if path.name == ".env" or (path.name.startswith(".env.") and path.name != ".env.example"):
            problems.append(f"arquivo de ambiente real versionável: {rel}")
            continue
        if path.suffix not in TEXT_SUFFIXES or not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for pattern in SECRET_PATTERNS:
            if pattern.search(text):
                problems.append(f"possível segredo em {rel} ({pattern.pattern[:24]}…)")
    for problem in problems:
        print(f"ERRO: {problem}")
    if not problems:
        print(f"estrutura ok: {len(REQUIRED)} arquivos obrigatórios, {len(files)} arquivos sem segredos")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
