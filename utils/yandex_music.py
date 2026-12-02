"""Серверный доступ к Яндекс Музыке для блока «Яндекс Музыка».

Все обращения к API Яндекса идут только отсюда (браузер их не делает):
токен администратора живёт в отдельной таблице и наружу не отдаётся,
публичная страница получает лишь данные текущего трека.

Состояние плеера читаем через Ynison (``simple.get_state``): клиент
подключается с device_id, вычисленным из токена, — параллельные вызовы
могут вытеснять друг друга (YnisonDeviceDisplacedError), поэтому первый
повтор делаем здесь же. Ответы кэшируются (Redis db1, паттерн
utils/rate_limit.py), чтобы при сотнях посетителей к Яндексу уходил
один запрос, а не один на каждого.
"""

import json
import logging
import time
from typing import Any, Optional
from urllib.parse import urljoin, urlparse

import httpx
from yandex_music import Client
from yandex_music.exceptions import (
    UnauthorizedError,
    YnisonDeviceDisplacedError,
    YnisonError,
    YnisonTimeoutError,
    YnisonUnauthorizedError,
)
from yandex_music.ynison import simple, utils as ynison_utils
from yandex_music.ynison.models.ynison_state import PlayablePlayableType

from utils.rate_limit import _get_redis

# типы playable, для которых есть полноценный трек в REST API
_TRACK_TYPES = (PlayablePlayableType.TRACK, PlayablePlayableType.LOCAL_TRACK)

logger = logging.getLogger(__name__)

# ── кэш трека ─────────────────────────────────────────────────
_CACHE_PREFIX = "aems:ym:track:"
_TTL_OK = 30  # обычный ответ: прогресс обновится не чаще раза в 30с
_TTL_NOTHING = 20  # «ничего не играет» — тоже кэшируем, не спамим в Яндекс
_TTL_ERROR = 60  # недоступен: не долбим Яндекс на каждый опрос страницы
_TTL_UNAUTHORIZED = 300  # битый токен: проверять снова раз в 5 минут

# fallback на память процесса, когда Redis недоступен
_memory: dict[str, tuple[float, dict]] = {}


def _cache_get(key: str) -> Optional[dict]:
    client = _get_redis()
    if client is not None:
        try:
            raw = client.get(key)
            if raw:
                return json.loads(raw)
        except Exception as exc:  # noqa: BLE001 — кэш не должен ронять запрос
            logger.warning("ym-cache: ошибка чтения (%s)", exc)
    expires, value = _memory.get(key, (0, {}))
    if expires > time.time():
        return value
    return None


def _cache_set(key: str, value: dict, ttl: int) -> None:
    _memory[key] = (time.time() + ttl, value)
    # память не растёт бесконечно: выкидываем протухшее
    if len(_memory) > 512:
        now = time.time()
        for stale in [k for k, (exp, _) in _memory.items() if exp <= now]:
            _memory.pop(stale, None)
    client = _get_redis()
    if client is not None:
        try:
            client.set(key, json.dumps(value, ensure_ascii=False), ex=ttl)
        except Exception as exc:  # noqa: BLE001
            logger.warning("ym-cache: ошибка записи (%s)", exc)


def invalidate_track_cache(profile_id: int) -> None:
    """Сброс кэша профиля (после смены/удаления токена)."""
    key = f"{_CACHE_PREFIX}{profile_id}"
    _memory.pop(key, None)
    client = _get_redis()
    if client is not None:
        try:
            client.delete(key)
        except Exception:  # noqa: BLE001
            pass


# ── обращения к Яндексу ───────────────────────────────────────

def validate_token(token: str) -> None:
    """Проверка токена при сохранении: бросает UnauthorizedError, если он
    не действителен (один быстрый REST-запрос, без вебсокета)."""
    Client(token).init()


def _get_state(token: str):
    """Состояние плеера с одним повтором при вытеснении device_id."""
    try:
        return simple.get_state(token, timeout=8)
    except YnisonDeviceDisplacedError:
        # параллельный запрос с тем же device_id (два воркера одновременно)
        time.sleep(0.3)
        return simple.get_state(token, timeout=8)


def _token_alive(token: str) -> bool:
    """Отличает истёкший токен от временных проблем Яндекса.

    simple.get_state при битом токене часто отваливается по таймауту,
    а не по Unauthorized — поэтому при таймауте проверяем токен отдельно.
    """
    try:
        Client(token).init()
        return True
    except UnauthorizedError:
        return False
    except Exception:  # noqa: BLE001 — Яндекс недоступен, токен не при чём
        return True


def _result(
    *,
    available: bool,
    reason: str | None = None,
    ttl: int,
    **fields: Any,
) -> dict:
    data: dict[str, Any] = {
        "available": available,
        "reason": reason,
        "playing": False,
        "title": "",
        "artists": [],
        "has_cover": False,
        "duration_ms": 0,
        "progress_ms": 0,
        "device": "",
        "track_url": "",
        # серверное поле: URL обложки для прокси, публичному ответу не нужно
        "_cover_url": None,
    }
    data.update(fields)
    data["_ttl"] = ttl
    return data


def _normalize_cover(uri: Optional[str]) -> Optional[str]:
    """Обложка вида ``avatars.yandex.net/...%%...`` → полный https-URL.

    Плейсхолдер ``%%`` заменяем на крупный размер (паттерн библиотеки:
    ``https://{uri.replace('%%', size)}``).
    """
    if not uri:
        return None
    url = uri if uri.startswith("http://") or uri.startswith("https://") else f"https://{uri}"
    return url.replace("%%", "1000x1000")


def _fetch_track(token: str) -> dict:
    """Один проход: состояние плеера → трек → автор/обложка из REST."""
    try:
        state = _get_state(token)
    except YnisonUnauthorizedError:
        return _result(available=False, reason="unauthorized", ttl=_TTL_UNAUTHORIZED)
    except YnisonTimeoutError:
        # таймаут начального кадра — обычно истёкший токен
        if not _token_alive(token):
            return _result(
                available=False, reason="unauthorized", ttl=_TTL_UNAUTHORIZED
            )
        return _result(available=False, reason="unavailable", ttl=_TTL_ERROR)
    except YnisonError:
        return _result(available=False, reason="unavailable", ttl=_TTL_ERROR)
    except Exception as exc:  # noqa: BLE001 — сеть/библиотека
        logger.warning("ym: ошибка состояния плеера: %s", exc)
        return _result(available=False, reason="unavailable", ttl=_TTL_ERROR)

    playable = ynison_utils.get_current_playable(state)
    if playable is None:
        return _result(available=False, reason="nothing_playing", ttl=_TTL_NOTHING)

    status = state.player_state.status
    device = ynison_utils.get_active_device(state)
    device_title = device.info.title if device is not None and device.info else ""
    playing = device is not None and not status.paused

    title = playable.title or ""
    artists: list[str] = []
    cover_url = _normalize_cover(playable.cover_url_optional)
    track_url = ""

    # автора и обложку в Ynison нет — дотягиваем из REST-кэша Яндекса
    if playable.playable_type in _TRACK_TYPES:
        try:
            tracks = Client(token).tracks([playable.playable_id])
            track = tracks[0] if tracks else None
        except UnauthorizedError:
            return _result(
                available=False, reason="unauthorized", ttl=_TTL_UNAUTHORIZED
            )
        except Exception as exc:  # noqa: BLE001 — не фатально: покажем без автора
            logger.warning("ym: не удалось получить трек %s: %s", playable.playable_id, exc)
            track = None
        if track is not None:
            artists = [artist.name for artist in track.artists if artist.name]
            if track.cover_uri:
                cover_url = _normalize_cover(track.cover_uri) or cover_url
            if not title:
                title = track.title or ""
        track_id = playable.playable_id.split(":")[0]
        if track_id.isdigit():
            track_url = f"https://music.yandex.ru/track/{track_id}"

    return _result(
        available=True,
        ttl=_TTL_OK,
        playing=playing,
        title=title,
        artists=artists,
        has_cover=bool(cover_url),
        duration_ms=max(0, status.duration_ms),
        progress_ms=max(0, ynison_utils.get_current_progress_ms(status)),
        device=device_title,
        track_url=track_url,
        _cover_url=cover_url,
    )


def get_track(profile_id: int, token: str) -> dict:
    """Данные текущего трека для публичной страницы (с кэшированием)."""
    key = f"{_CACHE_PREFIX}{profile_id}"
    cached = _cache_get(key)
    if cached is not None:
        return cached

    data = _fetch_track(token)
    ttl = data.pop("_ttl", _TTL_OK)
    _cache_set(key, data, ttl)
    return data


# ── прокси обложки ────────────────────────────────────────────

# обложки лежат только на CDN Яндекса; чужие хосты запрещены (SSRF)
_COVER_ALLOWED_SUFFIXES = (
    ".yandex.net",
    ".yandex.ru",
    ".yandex.com",
    ".yastatic.net",
    ".yandexcloud.net",
)
_COVER_MAX_BYTES = 5 * 1024 * 1024
_COVER_TIMEOUT = 10.0


def _cover_host_allowed(host: str) -> bool:
    host = (host or "").lower().rstrip(".")
    if not host:
        return False
    return any(host.endswith(suffix) for suffix in _COVER_ALLOWED_SUFFIXES)


def fetch_cover(url: str) -> Optional[tuple[bytes, str]]:
    """Скачивает обложку с CDN Яндекса.

    Каждый редирект снова проверяется по allowlist хостов — иначе
    ссылку можно было бы направить во внутреннюю сеть сервера (SSRF).
    """
    current = url
    for _ in range(3):
        parsed = urlparse(current)
        if parsed.scheme != "https" or not _cover_host_allowed(parsed.hostname or ""):
            logger.warning("ym-cover: хост не разрешён: %s", current)
            return None
        try:
            response = httpx.get(
                current, timeout=_COVER_TIMEOUT, follow_redirects=False
            )
        except httpx.HTTPError as exc:
            logger.warning("ym-cover: ошибка скачивания: %s", exc)
            return None
        if response.status_code in (301, 302, 303, 307, 308):
            location = response.headers.get("location")
            if not location:
                return None
            current = urljoin(current, location)
            continue
        if response.status_code != 200:
            logger.warning("ym-cover: HTTP %s", response.status_code)
            return None
        content_type = (response.headers.get("content-type") or "").split(";")[0]
        if not content_type.startswith("image/"):
            return None
        if len(response.content) > _COVER_MAX_BYTES:
            return None
        return response.content, content_type
    return None
