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
        """Ключ пользователя или None, если он ещё не выпущен."""
        user_id = self.__token_manager.decode_token(token, response).user_id
        api_key_db = self.__api_key_manager.get_by_user(user_id)
        if not api_key_db:
            return None
        return ApiKeySchema.model_validate(api_key_db)

    def regenerate(self, response: Response, token: str) -> ApiKeySchema:
        """Выпускает ключ или заменяет его на новый (старый перестаёт
        работать сразу — это и есть «перевыпуск»)."""
        user_id = self.__token_manager.decode_token(token, response).user_id
        api_key_db = self.__api_key_manager.rotate(user_id)
        return ApiKeySchema.model_validate(api_key_db)
