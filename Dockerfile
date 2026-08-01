FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY pyproject.toml README.md LICENSE alembic.ini ./
COPY migrations ./migrations
COPY src ./src
COPY scenarios ./scenarios
COPY contracts ./contracts
COPY docs ./docs
COPY scripts ./scripts
RUN pip install --upgrade pip && pip install '.[postgres,nats,valkey]'

RUN useradd --create-home --uid 10001 atl && \
    mkdir -p /app/data/evidence /app/artifacts && \
    chown -R atl:atl /app
USER atl

EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --start-period=15s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/healthz', timeout=2)"

ENTRYPOINT ["/bin/sh", "/app/scripts/entrypoint.sh"]
