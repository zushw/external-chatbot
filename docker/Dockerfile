# ---- base ----
FROM python:3.13-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=on \
    POETRY_VERSION=1.8.3 \
    POETRY_NO_INTERACTION=1 \
    POETRY_VIRTUALENVS_CREATE=false \
    PYTHONPATH=/app/src
WORKDIR /app

# OS deps (Postgres client for health/wait, build deps for psycopg/http libs)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential curl ca-certificates \
    libpq-dev gcc \
    postgresql-client \
 && rm -rf /var/lib/apt/lists/*

# Poetry
ENV POETRY_VERSION=2.1.4 \
    POETRY_NO_INTERACTION=1 \
    POETRY_VIRTUALENVS_CREATE=false \
    PYTHONPATH=/app/src
# instala exatamente a v2.1.4
RUN curl -sSL https://install.python-poetry.org | python3 - --version ${POETRY_VERSION}
ENV PATH="/root/.local/bin:${PATH}"

COPY pyproject.toml poetry.lock* ./
# com PEP 621, só use:
RUN poetry install --no-root
# App code
COPY src ./src
COPY docker/ ./docker

# Collect static optionally via entrypoint
EXPOSE 8080

# Default command set via entrypoint.sh
