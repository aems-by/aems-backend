from enum import Enum
from functools import lru_cache

import rsa
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_secret_key: str
    jwt_token_secret: str
    jwt_algorithm: str
    jwt_token_expiration_time_days: int
    db: str
    db_name: str
    db_user: str
    db_password: str
    db_host: str
    model_config = SettingsConfigDict(env_file=".env")


@lru_cache
def get_private_key():
    with open("private.pem", "rb") as f:
        private_key = rsa.PrivateKey.load_pkcs1(f.read())
    return private_key


@lru_cache
def get_settings():
    return Settings()
