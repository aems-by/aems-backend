import re
from datetime import datetime

from pydantic import BaseModel, EmailStr, validator, field_validator

from db.schemas.user.user_role import UserRole


class UserGetSchema(BaseModel):
    id: int
    email: EmailStr
    first_name: str
    second_name: str
    third_name: str
    phone: str
    role: UserRole
    educational_institution: str | None = None
    # флаги доступа: до одобрения администратором открыт только личный кабинет
    is_approved: bool = False
    email_verified: bool = False

    # блокировка администратором: в профиле видно, кто и почему
    is_blocked: bool = False
    blocked_reason: str | None = None
    blocked_by: int | None = None
    blocked_by_name: str | None = None
    blocked_at: datetime | None = None

    class Config:
        from_attributes = True

    @field_validator("phone")
    def validate_unique_phone_number(cls, value: str):
        pattern = re.compile(r"^\+\d{3}\(\d{2}\)\d{3}-\d{2}-\d{2}$")
        if pattern.match(value) is not None:
            return value
        ValueError(
            f"phone format is invalid; valid example :: +375(22)222-22-22, {value}"
        )
