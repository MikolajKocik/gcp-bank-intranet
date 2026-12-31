FROM python:3.15-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PYTHON_PREFERENCE=only-system

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

FROM python:3.15-slim AS runtime

WORKDIR /app

# Patch Debian OS packages and remove unused packaging tools (pip, setuptools, wheel, ensurepip)
# whose bundled/vendored wheels trigger CVEs (e.g., msgpack, setuptools, urllib3) in Trivy scans.
RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get upgrade -y --no-install-recommends \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/* \
    && python -m pip uninstall -y --no-cache-dir pip setuptools wheel \
    && rm -rf /usr/local/lib/python3.*/ensurepip /root/.cache \
    && groupadd --system app \
    && useradd --system --gid app --home-dir /app --no-create-home app

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080

COPY --from=builder --chown=app:app /app/.venv /app/.venv
COPY --chown=app:app app ./app
COPY --chown=app:app main.py ./main.py
COPY --chown=app:app prompts ./prompts

USER app

EXPOSE 8080

CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT} --proxy-headers"]
