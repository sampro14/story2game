# syntax=docker/dockerfile:1.7

# ---- build: resolve and install locked dependencies with uv ---------------------------
FROM python:3.13-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /uvx /bin/

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv

WORKDIR /src
COPY pyproject.toml uv.lock README.md ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --extra sqlite --no-install-project

COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --extra sqlite --no-editable

# ---- runtime: slim image, non-root user, no build tools --------------------------------
FROM python:3.13-slim AS runtime

LABEL org.opencontainers.image.title="story2game" \
      org.opencontainers.image.description="Turn microdrama scripts into playable choice games" \
      org.opencontainers.image.licenses="MIT"

RUN groupadd --system app && useradd --system --gid app --home /app app

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    S2G_ROOT=/app \
    S2G_CONFIG=config/production.yaml \
    S2G_STORAGE__ROOT=/data \
    S2G_CHECKPOINTER__SQLITE_PATH=/data/checkpoints.sqlite \
    S2G_ASSETS__CACHE_DIR=/data/cache

WORKDIR /app
COPY --from=build /opt/venv /opt/venv
COPY config ./config
COPY runtime ./runtime
COPY examples ./examples

RUN mkdir -p /data && chown -R app:app /data
VOLUME ["/data"]
USER app
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2)"

CMD ["uvicorn", "story2game.api.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
