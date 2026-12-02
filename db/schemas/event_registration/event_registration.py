from datetime import datetime

from pydantic import BaseModel, EmailStr, field_validator


class EventRegistrationCreateSchema(BaseModel):
    """Заявка на участие в мероприятии (публичная форма, гость без входа)."""

    full_name: str = ""
    email: EmailStr
    # ответы на кастомные поля формы: {"key": "value"}
    answers: dict[str, str | bool | None] = {}
    captcha_token: str | None = None
    # обязательные согласия при публичной регистрации (проверяются только
    # формой на сайте; открытый API работает под ключом организатора)
    personal_data_consent: bool = False
    portal_rules_consent: bool = False

    class Config:
        from_attributes = True

    @field_validator("full_name")
    @classmethod
    def validate_full_name(cls, value: str) -> str:
        value = " ".join((value or "").split())
        if value and len(value) > 255:
            raise ValueError("full_name is too long")
        return value


class EventRegistrationGetSchema(BaseModel):
    id: int
    event_id: int
    full_name: str
    email: str
    status: str
    answers: str
    created_at: datetime | None = None
    updated_at: datetime | None = None

    class Config:
        from_attributes = True
