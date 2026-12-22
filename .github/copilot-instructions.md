# Copilot instructions: acquired-inventory-hub

## Context
- Practice app for Huber's Project Catapult (M&A integration). Read-only API over acquired inventory.
- Source data is a MOCK of Oracle Fusion SCM REST resources. Never use real company names, URLs, credentials or data.
- Target: container on Azure Container Apps, deployed by GitHub Actions with OIDC. Infra as Bicep.

## Stack
- Python 3.12, FastAPI, Pydantic v2, httpx (async). Package and env management with uv (`pyproject.toml`, `uv.lock`).
- Tests: pytest, pytest-asyncio, respx for HTTP mocking. Lint and format: ruff. Types: mypy --strict on `src/`.
- Prefer existing, well-maintained libraries over custom code. Ask before adding a new dependency and say why.

## Architecture (keep layers swappable)
- `src/api/`: FastAPI routers only. No business logic, no direct I/O.
- `src/domain/`: pure logic and Pydantic models. No HTTP, no file or env access.
- `src/adapters/`: one module per external system, behind a Protocol interface defined in `domain/`.
  - `fusion_mock.py` reads `data/seed/`. A real Fusion adapter must be a drop-in replacement.
  - `fx_frankfurter.py` calls the Frankfurter API.
- `src/mcp_server/`: exposes domain functions as read-only MCP tools. No logic of its own.
- Config only via environment variables, loaded once with pydantic-settings. No secrets in code, tests or seed data.

## Coding rules
- Type hints everywhere. Small functions. Docstrings on public functions.
- Every outbound HTTP call: explicit timeout, retry with backoff on 5xx/timeouts only, structured error.
- Never swallow exception details: include the exception type in error details and log with `exc_info` at adapter boundaries.
- Never expose exception details in API responses; log them with `exc_info` at the adapter boundary.
- Use Fusion-style field names in adapters; map to clean snake_case domain models.
- Structured JSON logging; include a request/correlation id. Never log secrets or full payloads.
- API: versioned under `/v1`, paged list responses, RFC 7807 problem+json errors, OpenAPI kept accurate.
- Validate before you build a URL or query
- Normalize inputs according to their domain semantics before building cache keys so equivalent inputs share entries; preserve case when it is semantically significant.

## Tests
- Write or update tests with every change. Unit tests for `domain/` (no network). Contract tests for adapters with recorded responses.
- Target 80% coverage on `domain/` and `adapters/`.
- Keep test module names unique across test directories to avoid pytest import collisions.
- Tests that call external services must be opt-in, marked (for example, `live`), and skipped by default; routine tests must use mocks or fixtures.
- When a change specifies a coverage threshold, verify both line and branch coverage with `make check`.
- Validate GitHub Actions workflow changes with `actionlint`.

## Ways of working
- Never commit to `main`. Branch names: `feat/`, `fix/`, `chore/`, `docs/` + short kebab-case.
- Conventional Commits (`feat: add valuation endpoint`). One logical change per PR.
- Significant decisions go in `docs/adr/NNNN-title.md`.
- When unsure about a requirement, ask instead of guessing.
- Check `git status` before editing and preserve pre-existing unrelated changes.
