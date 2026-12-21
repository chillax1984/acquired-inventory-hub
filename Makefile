CONTAINER ?= podman
IMAGE ?= acquired-inventory-hub
TAG ?= local
PLATFORM ?=
HOST ?= 127.0.0.1
PORT ?= 8000

.PHONY: check lint format typecheck test fix run image-build image-run image-shell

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

image-build:                 ## build the application container image
	$(CONTAINER) build $(if $(strip $(PLATFORM)),--platform $(PLATFORM),) -t $(IMAGE):$(TAG) .

image-run: image-build       ## build and run the container, printing its API docs URL
	@echo "API docs: http://localhost:$(PORT)/docs"
	$(CONTAINER) run --rm -it --init -p $(PORT):8000 $(IMAGE):$(TAG)

image-shell:                 ## open a shell inside the application container
	$(CONTAINER) run --rm -it --entrypoint sh $(IMAGE):$(TAG)

run:     ## start the API locally with auto-reload
	@echo ""
	@echo "  API docs:   http://$(HOST):$(PORT)/docs"
	@echo "  Health:     http://$(HOST):$(PORT)/v1/health"
	@echo "  Valuation:  http://$(HOST):$(PORT)/v1/valuation?org=CRN-DAL&currency=EUR"
	@echo ""
	uv run uvicorn src.main:create_app --factory --reload --host $(HOST) --port $(PORT)