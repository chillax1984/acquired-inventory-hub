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

HOST ?= 127.0.0.1
PORT ?= 8000

run:     ## start the API locally with auto-reload
	@echo ""
	@echo "  API docs:   http://$(HOST):$(PORT)/docs"
	@echo "  Health:     http://$(HOST):$(PORT)/v1/health"
	@echo "  Valuation:  http://$(HOST):$(PORT)/v1/valuation?org=CRN-DAL&currency=EUR"
	@echo ""
	uv run uvicorn src.main:create_app --factory --reload --host $(HOST) --port $(PORT)