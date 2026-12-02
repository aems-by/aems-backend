from datetime import datetime

from pydantic import BaseModel


class ApiKeySchema(BaseModel):
    """Персональный API-ключ пользователя (открытые API и вебхуки).

    api_key заполняется только в ответе на перевыпуск (ключ показывается
    один раз); в остальных случаях None — в БД хранится лишь хэш.
    """

    api_key: str | None = None
    created_at: datetime | None = None
    last_used_at: datetime | None = None

    class Config:
        from_attributes = True
