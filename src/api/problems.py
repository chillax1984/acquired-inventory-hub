"""OpenAPI definitions for RFC 7807 problem responses."""

from typing import Any

_PROBLEM_SCHEMA: dict[str, Any] = {
    "type": "object",
    "required": ["type", "title", "status", "detail"],
    "properties": {
        "type": {"type": "string"},
        "title": {"type": "string"},
        "status": {"type": "integer"},
        "detail": {"type": "string"},
        "errors": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["field", "message", "type"],
                "properties": {
                    "field": {"type": "string"},
                    "message": {"type": "string"},
                    "type": {"type": "string"},
                },
            },
        },
    },
}


def problem_response(description: str) -> dict[str, Any]:
    """Return an OpenAPI response definition for an RFC 7807 problem."""

    return {
        "description": description,
        "content": {
            "application/problem+json": {
                "schema": _PROBLEM_SCHEMA,
            }
        },
    }
