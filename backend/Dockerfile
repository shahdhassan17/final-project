# Build context is the repo root (uv workspace): docker build -f backend/Dockerfile .
# External validation tools, pinned by version (not :latest) so image
# builds are reproducible. See docs/decisions/0003-external-tools-in-image.md.
# (BuildKit does not expand variables in COPY --from, hence named stages.)
ARG TERRAFORM_VERSION=1.17.3
ARG INFRACOST_VERSION=0.10.55
FROM hashicorp/terraform:${TERRAFORM_VERSION} AS terraform-bin
FROM infracost/infracost:${INFRACOST_VERSION} AS infracost-bin

FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/
COPY --from=terraform-bin /bin/terraform /usr/local/bin/terraform
COPY --from=infracost-bin /usr/bin/infracost /usr/local/bin/infracost

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_NO_PROGRESS=1

# Dependency layer first: cached unless lockfile/member manifests change.
COPY pyproject.toml uv.lock .python-version ./
COPY backend/pyproject.toml backend/pyproject.toml
COPY demo-app/pyproject.toml demo-app/pyproject.toml
RUN uv sync --frozen --no-dev --package backend

COPY backend/app ./backend/app

ENV PYTHONPATH=/app/backend \
    PATH="/app/.venv/bin:$PATH"
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
