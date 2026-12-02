"""Серверная проверка Cloudflare Turnstile.

Ранее капча проверялась только на фронте, теперь клиент передаёт
captcha_token (cf-turnstile-response), а сервер валидирует его через
canonical siteverify: https://challenges.cloudflare.com/turnstile/v0/siteverify

Если ключ `turnstile_secret` не задан в .env, проверка пропускается
(dev-режим), но rate-limit на входе работает в любом случае.

Секретный ключ (Site key: 0x4AAAAAAGMM29GzFoNazC0z):
https://dash.cloudflare.com → Turnstile → widget → Secret key → в .env:
    turnstile_secret="..."
"""

import logging

import requests as http_requests
from fastapi import HTTPException, Request
from starlette import status

from config import get_settings
from utils.rate_limit import get_client_ip

logger = logging.getLogger(__name__)

SITEVERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"


def verify_turnstile(
    client_token: str | None,
    request: Request,
    expected_action: str | None = None,
) -> None:
    """Бросает HTTPException, если капча не пройдена.

    При незаданном секретном ключе проверка пропускается (dev-режим).
    Если siteverify недоступен — запрос отклоняется (fail-closed):
    иначе недоступность Cloudflare открывала бы обход капчи. Перебор
    и так сдерживается rate-limit'ом.
    """
    settings = get_settings()
    secret = settings.turnstile_secret
    if not secret:
        return
    if not client_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "captcha required"},
        )

    payload = {
        "secret": secret,
        "response": client_token,
        "remoteip": get_client_ip(request),
    }
    try:
        response = http_requests.post(
            SITEVERIFY_URL, data=payload, timeout=10
        )
        data = response.json()
    except Exception:
        logger.warning("turnstile siteverify unavailable", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": "captcha verification unavailable"},
        )

    if not isinstance(data, dict):
        logger.warning("turnstile siteverify: unexpected payload")
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": "captcha verification unavailable"},
        )

    if not data.get("success"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "captcha verification failed"},
        )

    # виджет создавался с action login/register — сверяем
    action = data.get("action")
    if expected_action and action and action != expected_action:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "captcha verification failed"},
        )

    # hostname должен попадать в allowlist (задаётся в .env)
    hostnames = {
        h.strip()
        for h in settings.turnstile_hostnames.split(",")
        if h.strip()
    }
    hostname = data.get("hostname")
    if hostnames and hostname and hostname not in hostnames:
        logger.warning("turnstile hostname mismatch: %s", hostname)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "captcha verification failed"},
        )
