# Imagem de execução do pdf-intelligence (CLI em lote, sem servidor).
# Base fixada por digest: atualizar de propósito, junto com o lock (docs/DECISIONS.md).
ARG PYTHON_IMAGE=python:3.13-slim-bookworm@sha256:e7eb637a371cde6969075753238611dfda78dc9eeea4b5790708ebf4f1addee7

FROM ${PYTHON_IMAGE} AS build
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /src
RUN python -m venv /opt/venv
ENV PATH=/opt/venv/bin:$PATH
COPY requirements-runtime.txt ./
RUN pip install --require-hashes --no-deps -r requirements-runtime.txt
COPY pyproject.toml README.md LICENSE NOTICE AVALIACAO.md ./
COPY src ./src
RUN pip install --no-deps . \
    && pip uninstall --yes pip

FROM ${PYTHON_IMAGE} AS runtime
LABEL org.opencontainers.image.title="pdf-intelligence" \
      org.opencontainers.image.source="https://github.com/rodrigorosario-jpg/pdf-intelligence" \
      org.opencontainers.image.licenses="LicenseRef-PolyForm-Strict-1.0.0"
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    OMP_THREAD_LIMIT=1 \
    PATH=/opt/venv/bin:$PATH
# HTTPS e limite de espera: em algumas redes o download por HTTP (porta 80) trava sem dar erro.
RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources \
    && printf 'Acquire::Retries "5";\nAcquire::http::Timeout "20";\nAcquire::https::Timeout "20";\n' > /etc/apt/apt.conf.d/80-rede \
    && apt-get update \
    && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-por \
    && rm -rf /var/lib/apt/lists/* \
    && /usr/local/bin/python -m pip uninstall --yes --root-user-action ignore pip \
    && rm -rf /usr/local/lib/python3.*/ensurepip \
    && useradd --create-home --uid 10001 --shell /usr/sbin/nologin extrator
COPY --from=build /opt/venv /opt/venv
USER 10001:10001
WORKDIR /dados
ENTRYPOINT ["pdf-intel"]
CMD ["--help"]
