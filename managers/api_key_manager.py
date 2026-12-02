"""Выпуск, перевыпуск и проверка персональных API-ключей.

Ключ выдаётся в формате ``aems_<случайная строка>`` и передаётся в
заголовке ``X-API-Key``. В БД хранится только SHA-256-хэш ключа:
утечка таблицы api_keys не даёт работоспособных ключей. Сам ключ
показывается владельцу один раз — при выпуске/перевыпуске (в
настройках он больше не отдаётся).
"""

import hashlib
import secrets
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from db.crud.api_key.api_key import (
    create_api_key_db,
    delete_api_key_by_user_db,
    get_api_key_by_key_db,
    get_api_key_by_user_db,
    touch_api_key_db,
)
from db.crud.user.user import get_user_by_id_db
from db.models.api_key import ApiKey
from db.models.user import User

# «последний раз использован» обновляем не чаще раза в минуту,
# чтобы не писать в БД на каждый запрос открытого API
_TOUCH_INTERVAL = timedelta(seconds=60)


class ApiKeyManager:
    __KEY_PREFIX = "aems_"

    def __init__(self, db: Session):
        self.__db = db

    @classmethod
    def generate(cls) -> str:
        return cls.__KEY_PREFIX + secrets.token_urlsafe(32)

    @staticmethod
    def hash_key(raw_key: str) -> str:
        """SHA-256-хэш ключа — то, что хранится в БД."""
        return hashlib.sha256(raw_key.encode("utf-8")).hexdigest()

    def get_by_user(self, user_id: int) -> ApiKey | None:
        return get_api_key_by_user_db(self.__db, user_id)

    def get_or_create(self, user_id: int) -> ApiKey:
        api_key_db = self.get_by_user(user_id)
        if api_key_db:
            return api_key_db
        return create_api_key_db(
            self.__db, user_id, self.hash_key(self.generate())
        )

    def rotate(self, user_id: int) -> tuple[ApiKey, str]:
        """Заменяет ключ на новый: старый перестаёт работать сразу.

        Возвращает строку (запись в БД с хэшем, сырой ключ) — сырой
        ключ отдаётся владельцу один раз и в БД не сохраняется.
        """
        delete_api_key_by_user_db(self.__db, user_id)
        raw_key = self.generate()
        api_key_db = create_api_key_db(self.__db, user_id, self.hash_key(raw_key))
        return api_key_db, raw_key

    def delete(self, user_id: int) -> None:
        delete_api_key_by_user_db(self.__db, user_id)

    def authenticate(self, raw_key: str | None) -> User | None:
        """Пользователь по ключу из заголовка X-API-Key (или None)."""
        if not raw_key:
            return None
        raw_key = raw_key.strip()
        api_key_db = get_api_key_by_key_db(self.__db, self.hash_key(raw_key))
        if api_key_db is None:
            # миграция: раньше ключи лежали в БД открытым текстом —
            # при успешной проверке сразу заменяем значение хэшем
            api_key_db = get_api_key_by_key_db(self.__db, raw_key)
            if api_key_db is None:
                return None
            api_key_db.api_key = self.hash_key(raw_key)
            self.__db.commit()
        user_db = get_user_by_id_db(self.__db, api_key_db.user_id)
        if not user_db or user_db.is_blocked:
            return None

        now = datetime.utcnow()
        if (
            api_key_db.last_used_at is None
            or now - api_key_db.last_used_at > _TOUCH_INTERVAL
        ):
            touch_api_key_db(self.__db, api_key_db)
        return user_db
