from typing import Any

from app.core.redis import cache_get, cache_set

_TTL_SECONDS = 24 * 60 * 60


def get_cached_response(idempotency_key: str | None) -> Any | None:
    if idempotency_key is None:
        return None
    return cache_get(f"idempotency:{idempotency_key}")


def store_response(idempotency_key: str | None, response: Any) -> None:
    if idempotency_key is None:
        return
    cache_set(f"idempotency:{idempotency_key}", response, _TTL_SECONDS)
