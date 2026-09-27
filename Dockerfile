# Stage 1: Build & Dependency Resolution
FROM python:3.12-slim AS builder

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app

# Install system build dependencies and uv
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Install python dependencies into virtualenv
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-editable

# Copy application source code
COPY . .

# Collect static files with WhiteNoise (using dummy key for build phase)
RUN BABA_SECRET_KEY="build-dummy-key" \
    BLOSSOM_CDN_URL="https://cdn.iyou.me" \
    uv run python manage.py collectstatic --noinput

# Stage 2: Minimal Runtime Vessel
FROM python:3.12-slim AS runtime

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH" \
    PORT=8000

WORKDIR /app

# Create non-root system user and persistent data dir
RUN groupadd -g 10001 appuser && \
    useradd -u 10001 -g appuser -s /bin/sh -m appuser && \
    mkdir -p /app/data && \
    chown -R appuser:appuser /app

# Copy virtualenv, app code, and staticfiles from builder
COPY --from=builder --chown=appuser:appuser /app/.venv /app/.venv
COPY --from=builder --chown=appuser:appuser /app /app

USER appuser

EXPOSE 8000

ENTRYPOINT ["/app/docker-entrypoint.sh"]
CMD ["gunicorn", "baba.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "60"]
