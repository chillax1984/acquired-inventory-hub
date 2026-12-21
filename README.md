# acquired-inventory-hub

[![CI](https://github.com/chillax1984/acquired-inventory-hub/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/chillax1984/acquired-inventory-hub/actions/workflows/ci.yml)

Catapult practice app for inventory API on Azure.

## Purpose

Acquired Inventory Hub provides a read-only API over mock Oracle Fusion SCM inventory
resources. It is a practice application for merger and acquisition integration and
uses only fictional source data.

## Prerequisites

- Python 3.12
- uv

## Run in a container

With Podman installed (or Docker via `make CONTAINER=docker`), build and run the
image and open an interactive container shell with:

```bash
make image-build
make image-run
make image-shell
```

`image-run` prints the API docs URL before starting the container. Override
`CONTAINER`, `IMAGE`, `TAG`, `PORT`, or `PLATFORM` as needed, for example
`make CONTAINER=docker image-build` or `make PLATFORM=linux/amd64 image-build`.

## Commands

```bash
uv sync
uv run pytest
uv run uvicorn src.main:app --reload
```
