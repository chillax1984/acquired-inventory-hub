.PHONY: check lint format typecheck test fix run

check: lint typecheck test   ## run everything CI runs

lint:
	uv run ruff check .
	uv run ruff format --check .

typecheck:
	uv run mypy

test:
	uv run pytest --cov=src --cov-branch --cov-report=term-missing

fix:                         ## auto-fix lint + formatting
	uv run ruff check . --fix
	uv run ruff format .

run:     ## start the API locally with auto-reload
	uv run uvicorn src.main:create_app --factory --reload