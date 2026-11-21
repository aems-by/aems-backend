"""Серверная проверка Yandex SmartCaptcha.

Ранее капча проверялась только на фронте (декоративно): бэкенд токен
не получал. Теперь при регистрации/входе клиент передаёт captcha_token,
а сервер валидирует его у Яндекса.

Если ключ `smartcaptcha_secret` не задан в .env, проверка пропускается
(dev-режим), но rate-limit на входе работает в любом случае.

Как получить ключ: https://cloud.yandex.ru → SmartCaptcha → создать
captcha-объект → «Серверный ключ» → вписать в .env:
    smartcaptcha_secret="..."
"""

import logging

import requests as http_requests
from fastapi import HTTPException, Request
from starlette import status

from config import get_settings
from utils.rate_limit import get_client_ip

logger = logging.getLogger(__name__)

CHECK_URL = "https://api.smartcaptcha.yandex.ru/enterprise/check"


def verify_smartcaptcha(client_token: str | None, request: Request) -> None:
    """Бросает HTTPException, если капча не пройдена. При незаданном
    секретном ключе или недоступности API Яндекса проверка пропускается
    (fail-open), чтобы не ломать регистрацию/вход; перебор всё равно
    сдерживается rate-limit'ом."""
    settings = get_settings()
    secret = settings.smartcaptcha_secret
    if not secret:
        return
    if not client_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "captcha required"},
        )

    payload = {
        "clientToken": client_token,
        "serverSecret": secret,
        "url": str(request.url),
        "ip": get_client_ip(request),
        "userAgent": request.headers.get("user-agent", ""),
        "lang": request.headers.get("accept-language", "ru"),
    }
    try:
        response = http_requests.post(CHECK_URL, json=payload, timeout=5)
        data = response.json()
    except Exception:
        logger.warning("smartcaptcha check unavailable", exc_info=True)
        return

    if data.get("status") != "ok":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "captcha verification failed"},
        )
