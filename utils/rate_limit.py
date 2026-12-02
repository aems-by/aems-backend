"""Ограничение частоты запросов (скользящее окно на Redis).

Защита от перебора паролей/одноразовых кодов и массовой выборки
сертификатов. Счётчики живут в Redis (127.0.0.1), поэтому лимиты
одинаковы для всех uvicorn-воркеров и переживают рестарт процесса.
Если Redis недоступен — откат на локальный счётчик в памяти процесса:
лимиты временно ослабевают (на количество воркеров), но приложение
продолжает работать.

Важно: клиент определяется по X-Forwarded-For, который добавляет nginx,
поэтому бэкенд должен слушать только 127.0.0.1 (иначе заголовок можно
подделать, обращаясь к порту 8000 напрямую).
"""

import logging
import time
import uuid
from collections import defaultdict, deque

from fastapi import HTTPException, Request
from starlette import status

logger = logging.getLogger(__name__)

try:
    import redis as redis_lib
except ImportError:  # пакет не установлен — работаем только на памяти
    redis_lib = None

# отдельная БД (0 может занята другими приложениями) + префикс ключей
_REDIS_DB = 1
_KEY_PREFIX = "aems:rl:"
_redis_client = None
_redis_broken = False  # после первой ошибки не долбим Redis на каждый запрос

# fallback: локальные счётчики процесса (когда Redis недоступен)
_buckets: dict[str, deque] = defaultdict(deque)


def _get_redis():
    """Ленивое подключение к Redis; None — недоступен."""
    global _redis_client, _redis_broken
    if redis_lib is None or _redis_broken:
        return None
    if _redis_client is None:
        try:
            _redis_client = redis_lib.Redis(
                host="127.0.0.1",
                port=6379,
                db=_REDIS_DB,
                socket_timeout=0.2,
                socket_connect_timeout=0.2,
            )
            _redis_client.ping()
        except Exception as exc:  # noqa: BLE001 — любая ошибка сети/клиента
            logger.warning("rate-limit: Redis недоступен (%s), лимиты локальные", exc)
            _redis_broken = True
            _redis_client = None
    return _redis_client


def reset_redis_state() -> None:
    """Сброс состояния подключения (для тестов)."""
    global _redis_client, _redis_broken
    _redis_client = None
    _redis_broken = False


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        # первый элемент формирует сам клиент и может быть подделан,
        # последний — адрес, добавленный nginx (реальный клиент за прокси)
        parts = [p.strip() for p in forwarded.split(",") if p.strip()]
        if parts:
            return parts[-1]
    return request.client.host if request.client else "unknown"


def _allow_redis(key: str, limit: int, window_seconds: int) -> bool | None:
    """Скользящее окно на Redis (sorted set).

    True/False — результат, None — Redis недоступен (нужен fallback).
    """
    client = _get_redis()
    if client is None:
        return None
    now = time.time()
    try:
        pipe = client.pipeline()
        pipe.zremrangebyscore(key, 0, now - window_seconds)
        pipe.zcard(key)
        pipe.zadd(key, {uuid.uuid4().hex: now})
        pipe.expire(key, window_seconds)
        _, count, _, _ = pipe.execute()
        return count < limit
    except Exception as exc:  # noqa: BLE001
        logger.warning("rate-limit: ошибка Redis (%s), лимиты локальные", exc)
        global _redis_broken
        _redis_broken = True
        return None


def _allow_memory(key: str, limit: int, window_seconds: int) -> bool:
    """Скользящее окно в памяти процесса (fallback)."""
    now = time.monotonic()
    bucket = _buckets[key]
    while bucket and bucket[0] <= now - window_seconds:
        bucket.popleft()
    if len(bucket) >= limit:
        return False
    bucket.append(now)
    return True


def make_rate_limit(name: str, limit: int, window_seconds: int):
    """Фабрика зависимости FastAPI: не более limit запросов с одного IP
    за window_seconds, иначе 429."""

    def _rate_limit(request: Request) -> None:
        ip = get_client_ip(request)
        redis_key = f"{_KEY_PREFIX}{name}:{ip}"
        allowed = _allow_redis(redis_key, limit, window_seconds)
        if allowed is None:
            allowed = _allow_memory(f"{name}:{ip}", limit, window_seconds)
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={"error": "rate limit exceeded"},
            )

    return _rate_limit
