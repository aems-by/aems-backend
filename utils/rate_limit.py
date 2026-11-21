"""Ограничение частоты запросов (in-memory sliding window).

Защита от перебора паролей/одноразовых кодов и массовой выборки
сертификатов. Состояние хранится в памяти процесса — для одного
uvicorn-воркера достаточно; при рестарте сервиса счётчики сбрасываются.

Важно: клиент определяется по X-Forwarded-For, который добавляет nginx,
поэтому бэкенд должен слушать только 127.0.0.1 (иначе заголовок можно
подделать, обращаясь к порту 8000 напрямую).
"""

import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request
from starlette import status


_buckets: dict[str, deque] = defaultdict(deque)


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def make_rate_limit(name: str, limit: int, window_seconds: int):
    """Фабрика зависимости FastAPI: не более limit запросов с одного IP
    за window_seconds, иначе 429."""

    def _rate_limit(request: Request) -> None:
        key = f"{name}:{get_client_ip(request)}"
        now = time.monotonic()
        bucket = _buckets[key]
        while bucket and bucket[0] <= now - window_seconds:
            bucket.popleft()
        if len(bucket) >= limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={"error": "rate limit exceeded"},
            )
        bucket.append(now)

    return _rate_limit
