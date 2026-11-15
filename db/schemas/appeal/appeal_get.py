from datetime import datetime

from pydantic import BaseModel


class AppealMessageSchema(BaseModel):
    id: int
    sender_role: str
    sender_name: str | None = None
    text: str
    created_at: datetime


class AppealSchema(BaseModel):
    id: int
    recipient: str
    event_id: int | None = None
    event_name: str | None = None
    topic: str
    full_name: str
    phone: str | None = None
    email: str
    text: str
    status: str
    created_at: datetime
    messages: list[AppealMessageSchema] = []


class AppealEventSchema(BaseModel):
    """Короткий справочник мероприятий для выбора получателя в форме."""

    id: int
    name: str
