.PHONY: help install run test lint fmt clean

help:  ## show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-10s %s\n", $$1, $$2}'

install:  ## create .venv and install dependencies
	python3 -m venv .venv
	.venv/bin/pip install -U pip
	.venv/bin/pip install -r backend/requirements.txt ruff pre-commit
	.venv/bin/pre-commit install

run:  ## run the API on :8000
	.venv/bin/uvicorn app.main:app --reload --app-dir backend

test:  ## run the test suite
	.venv/bin/pytest

lint:  ## check style
	.venv/bin/ruff check .

fmt:  ## format code
	.venv/bin/ruff format .
	.venv/bin/ruff check --fix .

clean:  ## remove caches and the venv
	rm -rf .venv .pytest_cache .ruff_cache
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
