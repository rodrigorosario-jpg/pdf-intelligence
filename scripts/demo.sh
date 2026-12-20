#!/usr/bin/env bash
# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# Copyright (c) 2026 Rodrigo Rosario
# Atalhos da apresentação ao vivo, todos via Docker. Guia: docs/APRESENTACAO.md

set -euo pipefail

usage() {
  cat <<'EOF'
Uso: scripts/demo.sh <comando>

  verificar        checagem antes de começar (sem rede e sem cota)
  preparar         véspera: constrói a imagem, grava o plano B e exporta a imagem
  offline          ao vivo: extração sem IA e sem rede
  ia               ao vivo: extração com o Gemini nas páginas com dúvida
  plano-b          mostra a comparação layout x Gemini gravada na véspera
  carregar-imagem  sem internet: importa a imagem exportada

PDF padrão: entrada/Case_IA_Tabela_de_Precos_Exemplo.pdf. Outro: PDF=entrada/x.pdf scripts/demo.sh offline
EOF
  exit 1
}

cd "$(dirname "$0")/.."
mkdir -p entrada saida

PDF="${PDF:-entrada/Case_IA_Tabela_de_Precos_Exemplo.pdf}"
IMAGE="pdf-intelligence:local"
PLANO_B="saida/plano_b"
IMAGE_TAR="$PLANO_B/imagem-pdf-intelligence.tar.gz"
STEM="$(basename "$PDF" .pdf)"

ok() { printf '  [ok]    %s\n' "$*"; }
warn() { printf '  [aviso] %s\n' "$*"; }
fail() { printf '  [falha] %s\n' "$*"; }
die() {
  printf 'Erro: %s\n' "$*" >&2
  exit 1
}

# O Docker Desktop no macOS nem sempre põe o CLI no PATH.
find_docker() {
  command -v docker >/dev/null 2>&1 && return 0
  local mac="/Applications/Docker.app/Contents/Resources/bin"
  [ -x "$mac/docker" ] && export PATH="$mac:$PATH"
}

require_docker() { find_docker || die "CLI do Docker não encontrado"; }

# O contêiner só enxerga entrada/, montada em /dados/entrada.
require_pdf() {
  case "$PDF" in entrada/*) ;; *) die "o PDF precisa estar em entrada/: $PDF" ;; esac
  [ -f "$PDF" ] || die "PDF ausente: $PDF"
  CPDF="/dados/$PDF"
}

has_key() { [ -f .env ] && grep -Eq '^GEMINI_API_KEY=["'"'"']?[^"'"'"' ]+' .env; }

cmd_verificar() {
  local errors=0 mem
  echo "== Docker"
  if find_docker && docker info >/dev/null 2>&1; then
    ok "daemon ativo ($(docker version --format '{{.Server.Version}} {{.Server.Arch}}'))"
    mem=$(docker info --format '{{.MemTotal}}')
    if [ "$mem" -lt 3500000000 ]; then
      warn "VM do Docker com $((mem / 1048576)) MB; o contêiner pede 3 GB (Settings > Resources)"
    fi
  else
    fail "Docker indisponível: abra o Docker Desktop e espere ele iniciar"
    errors=$((errors + 1))
  fi
  if docker image inspect "$IMAGE" >/dev/null 2>&1; then
    ok "imagem $IMAGE presente"
  else
    fail "imagem ausente: 'preparar' (ou 'carregar-imagem' sem internet)"
    errors=$((errors + 1))
  fi

  echo "== Arquivos"
  if [ -f "$PDF" ]; then ok "PDF: $PDF"; else
    fail "PDF ausente: $PDF"
    errors=$((errors + 1))
  fi
  if has_key; then ok "GEMINI_API_KEY preenchida (valor não exibido)"; else warn "sem GEMINI_API_KEY: só o modo offline"; fi
  if [ -f "$PLANO_B/comparacao.txt" ]; then ok "plano B: $PLANO_B/comparacao.txt"; else warn "sem plano B: rode 'preparar'"; fi

  echo "== Extração offline de teste"
  if [ "$errors" -gt 0 ]; then
    warn "pulada: corrija as falhas acima"
  elif require_pdf && out=$(docker compose run --rm extrator extrair "$CPDF" --saida /dados/saida/verificacao --log WARNING 2>/dev/null); then
    ok "$out"
  else
    fail "extração offline falhou: rode 'offline' para ver o log"
    errors=$((errors + 1))
  fi

  echo
  [ "$errors" -eq 0 ] || die "$errors falha(s). Veja docs/APRESENTACAO.md, seção 'Falhas e recuperação'."
  echo "Pronto para apresentar."
}

cmd_preparar() {
  require_docker
  require_pdf
  mkdir -p "$PLANO_B"

  echo "== 1/4 Imagem (precisa de internet)"
  docker compose build

  echo "== 2/4 Extração offline de referência"
  docker compose run --rm extrator extrair "$CPDF" --saida "/dados/$PLANO_B/offline" --log WARNING

  echo "== 3/4 Comparação layout x Gemini (envia o PDF ao Google)"
  if ! has_key; then
    warn "sem GEMINI_API_KEY: plano B da IA não gravado"
  elif docker compose run --rm extrator-ia comparar "$CPDF" --ia gemini --saida "/dados/$PLANO_B/comparacao" \
    --log WARNING >"$PLANO_B/comparacao.tmp" && ! grep -q 'falhou' "$PLANO_B/comparacao.tmp"; then
    mv "$PLANO_B/comparacao.tmp" "$PLANO_B/comparacao.txt"
    cat "$PLANO_B/comparacao.txt"
  else
    cat "$PLANO_B/comparacao.tmp" 2>/dev/null && rm -f "$PLANO_B/comparacao.tmp"
    warn "a IA falhou em alguma página (503/504/429 vêm do Google): plano B não atualizado, rode de novo mais tarde"
  fi

  echo "== 4/4 Imagem exportada para uso sem internet"
  docker save "$IMAGE" | gzip >"$IMAGE_TAR"
  ok "$IMAGE_TAR ($(du -h "$IMAGE_TAR" | cut -f1))"
}

cmd_offline() {
  require_docker
  require_pdf
  docker compose run --rm extrator extrair "$CPDF" --saida /dados/saida/ao_vivo
  echo "Planilha: saida/ao_vivo/$STEM.xlsx"
}

cmd_ia() {
  require_docker
  require_pdf
  has_key || die "sem GEMINI_API_KEY no .env: use 'plano-b'"
  echo "Travou? Ctrl+C e 'scripts/demo.sh plano-b'."
  docker compose run --rm extrator-ia extrair "$CPDF" --ia gemini --saida /dados/saida/ao_vivo_ia
  echo "Planilha: saida/ao_vivo_ia/$STEM.xlsx"
}

cmd_plano_b() {
  [ -f "$PLANO_B/comparacao.txt" ] || die "plano B não gravado: rode 'preparar' com internet"
  cat "$PLANO_B/comparacao.txt"
  echo "Gravado em $(date -r "$PLANO_B/comparacao.txt" '+%d/%m/%Y %H:%M'), numa execução real."
  echo "Planilha: $PLANO_B/comparacao/$STEM.xlsx"
}

cmd_carregar_imagem() {
  require_docker
  [ -f "$IMAGE_TAR" ] || die "não achei $IMAGE_TAR (gere com 'preparar')"
  gunzip -c "$IMAGE_TAR" | docker load
}

case "${1:-}" in
  verificar) cmd_verificar ;;
  preparar) cmd_preparar ;;
  offline) cmd_offline ;;
  ia) cmd_ia ;;
  plano-b) cmd_plano_b ;;
  carregar-imagem) cmd_carregar_imagem ;;
  *) usage ;;
esac
