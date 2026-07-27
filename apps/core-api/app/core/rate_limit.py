import logging
import time

import jwt
import redis
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.core.config import settings
from app.core.redis import redis_client

logger = logging.getLogger(__name__)

_WINDOW_SECONDS = 60
_MAX_REQUESTS_PER_WINDOW = 120


def _identify_client(request: Request) -> str:
    """Rate limit per authenticated user where possible — an IP-based limit
    alone would let one user on a shared/NAT'd network throttle everyone else
    behind it. Falls back to IP for unauthenticated requests (e.g. login)."""
    auth_header = request.headers.get("authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header.removeprefix("Bearer ")
        try:
            payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
            return f"user:{payload['sub']}"
        except jwt.PyJWTError:
            pass
    client_host = request.client.host if request.client else "unknown"
    return f"ip:{client_host}"


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if not request.url.path.startswith("/api/v1/"):
            return await call_next(request)

        client_id = _identify_client(request)
        window = int(time.time()) // _WINDOW_SECONDS
        key = f"ratelimit:{client_id}:{window}"

        try:
            count = redis_client.incr(key)
            if count == 1:
                redis_client.expire(key, _WINDOW_SECONDS)
        except redis.RedisError:
            logger.warning("Redis unavailable for rate limiting; failing open")
            return await call_next(request)

        if count > _MAX_REQUESTS_PER_WINDOW:
            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Try again shortly."},
                headers={"Retry-After": str(_WINDOW_SECONDS)},
            )

        return await call_next(request)
