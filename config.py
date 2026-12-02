from enum import Enum
from functools import lru_cache
from typing import Dict

import rsa
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_secret_key: str
    jwt_token_secret: str
    jwt_algorithm: str
    jwt_token_expiration_time_days: int
    reset_token_expiration_time_days: int
    verification_token_expiration_time_days: int = 30
    db: str
    db_name: str
    db_user: str
    db_password: str
    db_host: str
    mail_host: str
    mail_port: str
    mail_user_sender: Dict[str, str]
    mail_system_sender: Dict[str, str]
    path_to_guide: str
    registration_template: str
    participant_registration_template: str
    judge_registration_template: str
    user_feedback_template: str
    protocol_template: str
    password_changed_notice_template: str
    template_loader: str
    nomination_event_registration_template: str
    path_to_wkhtmltopdf: str
    path_to_logo: str
    domain_url: str
    events_url: str
    first_login_with_token_url: str
    reset_password_notice_template: str
    general_msg_template: str
    telegram_bot_token: str
    telegram_bot_username: str
    # debug=False: продакшен-режим — включён журнал запросов
    # (таблицы requests/responses, см. logging_middleware в main.py).
    # True — только локальная отладка без записи журнала.
    debug: str = "False"
    # Дополнительные разрешённые IP/сети для входа (через запятую)
    allowed_ip_cidrs: str = ""
    # Адрес, с которого администратору доступны чужие участники и
    # мероприятия; с любого другого адреса чужие данные не отображаются
    admin_full_access_ip: str = "201.58.181.127"
    # Серверный ключ Cloudflare Turnstile (пусто = проверка капчи выключена)
    turnstile_secret: str = ""
    # Ожидаемые hostnames от siteverify через запятую (пусто = не проверять)
    turnstile_hostnames: str = ""
    # Secure-флаг куки авторизации: True для https (прод),
    # False — на http-тестовом стенде, иначе браузер не сохранит куку
    cookie_secure: bool = True
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_private_key():
    with open("private.pem", "rb") as f:
        private_key = rsa.PrivateKey.load_pkcs1(f.read())
    return private_key


@lru_cache
def get_settings():
    return Settings()
