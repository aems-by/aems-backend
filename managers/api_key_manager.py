"""Выпуск, перевыпуск и проверка персональных API-ключей.

Ключ выдаётся в формате ``aems_<случайная строка>`` и передаётся в
заголовке ``X-API-Key``. Хранится в БД открытым (как JWT в таблице
tokens): пользователь должен видеть его в настройках, чтобы можно было
скопировать и передать в свой сервис.
"""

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

    def get_by_user(self, user_id: int) -> ApiKey | None:
        return get_api_key_by_user_db(self.__db, user_id)

    def get_or_create(self, user_id: int) -> ApiKey:
        api_key_db = self.get_by_user(user_id)
        if api_key_db:
            return api_key_db
        return create_api_key_db(self.__db, user_id, self.generate())

    def rotate(self, user_id: int) -> ApiKey:
        """Заменяет ключ на новый: старый перестаёт работать сразу."""
        delete_api_key_by_user_db(self.__db, user_id)
        return create_api_key_db(self.__db, user_id, self.generate())

    def delete(self, user_id: int) -> None:
        delete_api_key_by_user_db(self.__db, user_id)

    def authenticate(self, raw_key: str | None) -> User | None:
        """Пользователь по ключу из заголовка X-API-Key (или None)."""
        if not raw_key:
            return None
        api_key_db = get_api_key_by_key_db(self.__db, raw_key.strip())
        if not api_key_db:
            return None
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
