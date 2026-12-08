# syntax=docker/dockerfile:1

# --- build: resolve and install the project into a venv with uv -------------------------------------------------
FROM python:3.12-slim-trixie AS build
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0 \
    UV_PROJECT_ENVIRONMENT=/app/.venv

WORKDIR /src

# Dependencies first, so code changes don't reinstall them.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    uv sync --frozen --no-dev --no-install-project --no-editable

COPY pyproject.toml uv.lock README.md ./
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-editable

# --- runtime ----------------------------------------------------------------------------------------------------
FROM python:3.12-slim-trixie

LABEL org.opencontainers.image.title="eo1bian-server" \
      org.opencontainers.image.description="Streams portrait pictures and videos to an Electric Objects EO1 frame running eo1bian" \
      org.opencontainers.image.source="https://github.com/chairman2s/eo1bian-server"

RUN apt-get update \
 && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu-core \
 && rm -rf /var/lib/apt/lists/*

COPY --from=build /app/.venv /app/.venv

ENV PATH="/app/.venv/bin:$PATH" \
    PHOTOS_DIR=/photos \
    DATA_DIR=/data \
    PYTHONUNBUFFERED=1

# Runs as root on purpose: ZimaOS creates the /DATA/AppData bind-mount folder as root, so a non-root user could
# not write /data, and the library is mounted read-only, so root can't change the source files anyway.

WORKDIR /data
VOLUME /data
EXPOSE 8090

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8090/healthz', timeout=4)"]

CMD ["python", "-m", "eo1server"]
