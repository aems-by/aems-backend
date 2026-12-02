from datetime import datetime

from pydantic import BaseModel, Field, field_validator

from utils.ssrf import safe_url_error

# типы событий, на которые можно подписаться
WEBHOOK_EVENT_TYPES = (
    "registration.created",
    "registration.status_changed",
    "event.created",
)


class WebhookCreateSchema(BaseModel):
    """Новая подписка на события портала."""

    url: str = Field(min_length=8, max_length=500)
    events: list[str] = Field(default_factory=lambda: ["registration.created"])

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        value = value.strip()
        if not value.startswith(("http://", "https://")):
            raise ValueError("url must start with http:// or https://")
        if any(char.isspace() for char in value):
            raise ValueError("url must not contain whitespace")
        # SSRF: без loopback/private/metadata-адресов
        error = safe_url_error(value)
        if error:
            raise ValueError(error)
        return value

    @field_validator("events")
    @classmethod
    def validate_events(cls, value: list[str]) -> list[str]:
        unknown = [event for event in value if event not in WEBHOOK_EVENT_TYPES]
        if unknown:
            raise ValueError(f"unknown events: {', '.join(unknown)}")
        if not value:
            raise ValueError("events must not be empty")
        # без дублей, в порядке объявленных типов
        return [event for event in WEBHOOK_EVENT_TYPES if event in value]


class WebhookSchema(BaseModel):
    """Подписка в настройках пользователя (secret видит только владелец)."""

    id: int
    url: str
    events: list[str]
    is_active: bool
    secret: str
    created_at: datetime | None = None
    last_status: int | None = None
    last_delivered_at: datetime | None = None
    last_error: str | None = None

    class Config:
        from_attributes = True


class WebhookUpdateSchema(BaseModel):
    """Частичное обновление подписки (адрес, события, вкл/выкл)."""

    url: str | None = Field(default=None, min_length=8, max_length=500)
    events: list[str] | None = None
    is_active: bool | None = None

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value.startswith(("http://", "https://")):
            raise ValueError("url must start with http:// or https://")
        if any(char.isspace() for char in value):
            raise ValueError("url must not contain whitespace")
        # SSRF: без loopback/private/metadata-адресов
        error = safe_url_error(value)
        if error:
            raise ValueError(error)
        return value

    @field_validator("events")
    @classmethod
    def validate_events(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        unknown = [event for event in value if event not in WEBHOOK_EVENT_TYPES]
        if unknown:
            raise ValueError(f"unknown events: {', '.join(unknown)}")
        if not value:
            raise ValueError("events must not be empty")
        return [event for event in WEBHOOK_EVENT_TYPES if event in value]
