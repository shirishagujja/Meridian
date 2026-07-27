import json
import logging
from typing import Any

import redis

from app.core.config import settings

logger = logging.getLogger(__name__)

redis_client = redis.Redis.from_url(
    settings.redis_url,
    decode_responses=True,
    socket_connect_timeout=0.2,
    socket_timeout=0.2,
    retry_on_timeout=False,
)


def cache_get(key: str) -> Any | None:
    try:
        raw = redis_client.get(key)
    except redis.RedisError:
        logger.warning("Redis unavailable on cache_get(%s); treating as cache miss", key)
        return None
    return json.loads(raw) if raw is not None else None


def cache_set(key: str, value: Any, ttl_seconds: int) -> None:
    try:
        redis_client.set(key, json.dumps(value), ex=ttl_seconds)
    except redis.RedisError:
        logger.warning("Redis unavailable on cache_set(%s); skipping cache write", key)


def cache_delete_prefix(prefix: str) -> None:
    """Fine for our cache sizes (per-user keyspaces). At real scale this
    would be replaced by tagged cache keys instead of a SCAN."""
    try:
        for key in redis_client.scan_iter(match=f"{prefix}*"):
            redis_client.delete(key)
    except redis.RedisError:
        logger.warning("Redis unavailable on cache_delete_prefix(%s); stale cache may linger", prefix)
