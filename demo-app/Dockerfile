# Build context is the repo root (uv workspace): docker build -f demo-app/Dockerfile .
FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_NO_PROGRESS=1

# Dependency layer first: cached unless lockfile/member manifests change.
COPY pyproject.toml uv.lock .python-version ./
COPY backend/pyproject.toml backend/pyproject.toml
COPY demo-app/pyproject.toml demo-app/pyproject.toml
RUN uv sync --frozen --no-dev --package demo-app

COPY demo-app/app.py ./demo-app/app.py

ENV PYTHONPATH=/app/demo-app \
    PATH="/app/.venv/bin:$PATH"
EXPOSE 8000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
