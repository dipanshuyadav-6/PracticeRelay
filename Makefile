.PHONY: install run test lint eval

install:   ## install Python 3.12 + dependencies into .venv
	uv sync

run:       ## start the app on http://127.0.0.1:8000 (seeds data automatically)
	uv run practice-relay

test:
	uv run pytest

lint:
	uv run ruff check . && uv run ruff format --check .

eval:      ## run the evaluation suite (rules baseline, plus AI if ANTHROPIC_API_KEY is set)
	uv run python -m evals.run
