.PHONY: help install run test lint fmt infra-check clean

help:  ## show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-10s %s\n", $$1, $$2}' | sort

install:  ## sync uv workspace and install pre-commit hooks
	uv sync --all-packages
	uv run pre-commit install

run:  ## run the API on :8000
	uv run uvicorn app.main:app --reload --app-dir backend

test:  ## run the test suite
	uv run pytest

lint:  ## check style
	uv run ruff check .

fmt:  ## format code
	uv run ruff format .
	uv run ruff check --fix .

infra-check:  ## verify external infra binaries are installed
	@for t in terraform checkov infracost; do \
		if command -v $$t >/dev/null 2>&1; then echo "ok:      $$t ($$(command -v $$t))"; \
		else echo "MISSING: $$t — required for the infrastructure track; mock/local mode works without it"; fi; \
	done

clean:  ## remove caches and the venv (Unix shells; on Windows delete .venv manually)
	rm -rf .venv .pytest_cache .ruff_cache
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
