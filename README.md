# acquired-inventory-hub
Catapult practice app for inventory API on Azure.

## Purpose

Acquired Inventory Hub provides a read-only API over mock Oracle Fusion SCM inventory
resources. It is a practice application for merger and acquisition integration and
uses only fictional source data.

## Prerequisites

- Python 3.12
- uv

## Commands

```bash
uv sync
uv run pytest
uv run uvicorn src.main:app --reload
```
