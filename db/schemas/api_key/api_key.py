from datetime import datetime

from pydantic import BaseModel


class ApiKeySchema(BaseModel):
    """Персональный API-ключ пользователя (открытые API и вебхуки)."""

    api_key: str
    created_at: datetime | None = None
    last_used_at: datetime | None = None

    class Config:
        from_attributes = True
