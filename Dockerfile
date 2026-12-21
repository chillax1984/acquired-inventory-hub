FROM ghcr.io/astral-sh/uv:0.14.0 AS uv

FROM python:3.12-slim AS builder

COPY --from=uv /uv /uvx /bin/

WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project

COPY src/ ./src/
COPY data/ ./data/

FROM python:3.12-slim AS runtime

WORKDIR /app

RUN useradd --uid 10001 --create-home --shell /usr/sbin/nologin app

COPY --from=builder --chown=app:app /app/.venv .venv
COPY --from=builder --chown=app:app /app/src ./src
COPY --from=builder --chown=app:app /app/data ./data

ENV PATH="/app/.venv/bin:${PATH}" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

EXPOSE 8000
USER app

CMD ["uvicorn", "src.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
