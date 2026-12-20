# Imagem de execução do pdf-intelligence.
# Roda como usuário sem privilégios, sem rede obrigatória e com o Tesseract em português.
FROM python:3.13-slim-bookworm AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    OMP_THREAD_LIMIT=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-por \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements-lock.txt pyproject.toml README.md LICENSE NOTICE AVALIACAO.md ./
COPY src ./src
RUN pip install -r requirements-lock.txt && pip install --no-deps . \
    && useradd --create-home --uid 10001 extrator

USER extrator
WORKDIR /dados
ENTRYPOINT ["pdf-intel"]
CMD ["--help"]
