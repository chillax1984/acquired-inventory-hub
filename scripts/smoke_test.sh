#!/bin/sh

set -eu

: "${CONTAINER:=podman}"
: "${IMAGE:=acquired-inventory-hub}"
: "${TAG:=local}"
: "${PORT:=8000}"
: "${SMOKE_NAME:=${IMAGE}-smoke}"

started=0

cleanup() {
    status=$?
    trap - 0
    if [ "$started" -eq 1 ]; then
        if [ "$status" -ne 0 ]; then
            "$CONTAINER" logs "$SMOKE_NAME" || true
        fi
        "$CONTAINER" rm -f "$SMOKE_NAME" >/dev/null 2>&1 || status=1
    fi
    exit "$status"
}

trap cleanup 0
trap 'exit 1' HUP INT TERM

"$CONTAINER" run -d --init --name "$SMOKE_NAME" -p "$PORT:8000" "$IMAGE:$TAG"
started=1

curl --fail --silent --retry 15 --retry-delay 1 --retry-all-errors \
    "http://127.0.0.1:$PORT/v1/health"

items_response=$(curl --fail "http://127.0.0.1:$PORT/v1/items?limit=1")
printf '%s' "$items_response" | grep -Fq '"items"'

"$CONTAINER" stop "$SMOKE_NAME"
container_logs=$("$CONTAINER" logs "$SMOKE_NAME" 2>&1)
printf '%s\n' "$container_logs" | grep -Fq 'Application shutdown complete'
