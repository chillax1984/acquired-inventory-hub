#!/bin/sh

set -eu

: "${CONTAINER:=podman}"
: "${IMAGE:=acquired-inventory-hub}"
: "${TAG:=local}"
: "${PORT:=8000}"
: "${SMOKE_NAME:=${IMAGE}-smoke}"

started=0

log() { printf '==> %s\n' "$*" >&2; }

cleanup() {
    status=$?
    trap - 0
    if [ "$started" -eq 1 ]; then
        if [ "$status" -ne 0 ]; then
            log "FAILED (exit $status) - container logs:"
            "$CONTAINER" logs "$SMOKE_NAME" >&2 || true
        fi
        "$CONTAINER" rm -f "$SMOKE_NAME" >/dev/null 2>&1 || status=1
    fi
    exit "$status"
}

trap cleanup 0
trap 'exit 1' HUP INT TERM

log "Starting $IMAGE:$TAG as $SMOKE_NAME on port $PORT"

"$CONTAINER" run -d --init --name "$SMOKE_NAME" -p "$PORT:8000" "$IMAGE:$TAG"
started=1

log "Waiting for readiness"
curl --fail --silent --show-error --retry 15 --retry-delay 1 --retry-all-errors \
    --output /dev/null --write-out '    OK  GET %{url_effective} -> HTTP %{http_code}\n' \
    "http://127.0.0.1:$PORT/v1/health" >&2

log "Probing /v1/items"
items_response=$(curl --fail --silent --show-error \
    --write-out '\n    OK  GET %{url_effective} -> HTTP %{http_code}' \
    "http://127.0.0.1:$PORT/v1/items?limit=1")
printf '%s\n' "$items_response" | tail -n 1 >&2
printf '%s' "$items_response" | grep -Fq '"items"'
log "/v1/items response contains \"items\""

log "Stopping container (SIGTERM)"

"$CONTAINER" stop "$SMOKE_NAME"
container_logs=$("$CONTAINER" logs "$SMOKE_NAME" 2>&1)
printf '%s\n' "$container_logs" | grep -Fq 'Application shutdown complete'

log "Shutdown was graceful"
log "Smoke test passed"
