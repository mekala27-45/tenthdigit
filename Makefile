# Tenthdigit. Every target is a step a person or the CI runs. make help lists them.
PY := uv run python

.PHONY: help setup hooks gates lint types test manifest render check

help:
	@grep -E '^[a-z-]+:' Makefile | sed 's/:.*//' | sort | tr '\n' ' '; echo

setup:
	uv sync --frozen
	git config core.hooksPath .githooks

hooks:
	git config core.hooksPath .githooks

manifest:
	$(PY) scripts/build_manifest.py

render: manifest
	$(PY) scripts/check_published_numbers.py --write

gates:
	$(PY) scripts/gates.py

lint:
	uv run ruff check .
	uv run ruff format --check .

types:
	uv run mypy

test:
	uv run pytest

check: lint types test gates
