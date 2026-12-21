CONTAINER ?= podman
IMAGE ?= acquired-inventory-hub
TAG ?= local
PLATFORM ?=
SMOKE_NAME ?= $(IMAGE)-smoke
HOST ?= 127.0.0.1
PORT ?= 8000

.PHONY: check lint format typecheck test fix run image-build image-run image-shell image-smoke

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

image-smoke: image-build     ## build and smoke-test the container
	@set -eu; \
	started=0; \
	cleanup() { status=$$?; trap - 0; if [ "$$started" -eq 1 ]; then $(CONTAINER) rm -f $(SMOKE_NAME) >/dev/null 2>&1 || status=1; fi; exit "$$status"; }; \
	trap cleanup 0; \
	trap 'exit 1' HUP INT TERM; \
	$(CONTAINER) run -d --init --name $(SMOKE_NAME) -p $(PORT):8000 $(IMAGE):$(TAG); \
	started=1; \
	curl --fail --silent --retry 15 --retry-delay 1 --retry-all-errors http://127.0.0.1:$(PORT)/v1/health; \
	items_response=$$(curl --fail http://127.0.0.1:$(PORT)/v1/items?limit=1); \
	printf '%s' "$$items_response" | grep -Fq '"items"'; \
	$(CONTAINER) stop $(SMOKE_NAME); \
	container_logs=$$($(CONTAINER) logs $(SMOKE_NAME) 2>&1); \
	printf '%s\n' "$$container_logs" | grep -Fq 'Application shutdown complete'

run:     ## start the API locally with auto-reload
	@echo ""
	@echo "  API docs:   http://$(HOST):$(PORT)/docs"
	@echo "  Health:     http://$(HOST):$(PORT)/v1/health"
	@echo "  Valuation:  http://$(HOST):$(PORT)/v1/valuation?org=CRN-DAL&currency=EUR"
	@echo ""
	uv run uvicorn src.main:create_app --factory --reload --host $(HOST) --port $(PORT)