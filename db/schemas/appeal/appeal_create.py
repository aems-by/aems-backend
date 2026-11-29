from pydantic import BaseModel, EmailStr, Field


class AppealCreateSchema(BaseModel):
    """Данные нового обращения (публичная форма, автор может быть гостем)."""

    recipient: str = Field(min_length=1, max_length=16)  # только "event": обращения к администрации закрыты
    event_id: int | None = None  # обязателен при recipient == "event"
    topic: str = Field(min_length=1, max_length=255)
    full_name: str = Field(min_length=2, max_length=255)
    phone: str | None = Field(default=None, max_length=64)
    email: EmailStr
    text: str = Field(min_length=5, max_length=3000)


class AppealReplySchema(BaseModel):
    """Ответ адресата (администратора/организатора) на обращение."""

    text: str = Field(min_length=1, max_length=3000)
