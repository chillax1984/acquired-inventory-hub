# 1. Stack and layering

Date: 2026-12-18

## Status

Accepted

## Context

The acquired-inventory-hub is a practice application for a merger and acquisition integration. It exposes a read-only inventory API over mock Oracle Fusion SCM data and is intended to run on Azure Container Apps.

## Decision

- Use Python 3.12, FastAPI, Pydantic v2, async httpx, and uv for package and environment management.
- Use pytest, pytest-asyncio, respx, ruff, and strict mypy for validation.
- Deploy containers with GitHub Actions using OIDC and provision infrastructure with Bicep.
- Keep FastAPI routers only in `src/api/`.
- Keep pure models and domain logic in `src/domain/`, with no HTTP, file, or environment access.
- Put external systems behind Protocol interfaces defined in `src/domain/`.
- Implement one adapter module per external system in `src/adapters/`.
- Expose domain functions as read-only MCP tools from `src/mcp_server/` without implementing business logic there.
- Load configuration once from environment variables with pydantic-settings.
- Never place real company names, URLs, credentials, or data in the source or seed data.

## Consequences

The application starts with clear boundaries that allow adapters and external integrations to be replaced independently. Mock data and infrastructure may be added later without coupling domain logic to an implementation.
