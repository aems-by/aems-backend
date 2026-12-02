"""Персональный API-ключ пользователя (настройки, перевыпуск)."""

from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.api_key.api_key import ApiKeySchema
from managers.api_key_manager import ApiKeyManager
from managers.token import TokenManager


class ApiKeyService:
    def __init__(self, db: Session):
        self.__db = db
        self.__token_manager = TokenManager(db)
        self.__api_key_manager = ApiKeyManager(db)

    def current(
        self, response: Response, token: str
    ) -> ApiKeySchema | None:
        """Запись о ключе или None, если он ещё не выпущен.

        Сам ключ не отдаётся повторно: в БД хранится только его хэш
        (см. ApiKeyManager). Увидеть значение можно лишь один раз —
        сразу после выпуска/перевыпуска.
        """
        user_id = self.__token_manager.decode_token(token, response).user_id
        api_key_db = self.__api_key_manager.get_by_user(user_id)
        if not api_key_db:
            return None
        return ApiKeySchema(
            api_key=None,
            created_at=api_key_db.created_at,
            last_used_at=api_key_db.last_used_at,
        )

    def regenerate(self, response: Response, token: str) -> ApiKeySchema:
        """Выпускает ключ или заменяет его на новый (старый перестаёт
        работать сразу — это и есть «перевыпуск»). Сырой ключ возвращается
        один раз; повторно он недоступен — только перевыпуск."""
        user_id = self.__token_manager.decode_token(token, response).user_id
        api_key_db, raw_key = self.__api_key_manager.rotate(user_id)
        return ApiKeySchema(
            api_key=raw_key,
            created_at=api_key_db.created_at,
            last_used_at=api_key_db.last_used_at,
        )
