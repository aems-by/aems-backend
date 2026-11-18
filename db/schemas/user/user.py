import re

from pydantic import BaseModel, EmailStr, validator, field_validator

from db.schemas.user.user_role import UserRole


class UserSchema(BaseModel):
    email: EmailStr
    first_name: str
    second_name: str
    third_name: str
    phone: str
    role: UserRole
    educational_institution: str | None = None

    class Config:
        from_attributes = True

    @field_validator("phone")
    def validate_unique_phone_number(cls, value: str):
        pattern = re.compile(r"^\+\d{3}\(\d{2}\)\d{3}-\d{2}-\d{2}$")
        if pattern.match(value) is not None:
            return value
        # Без raise ошибочное значение превращалось в None и падало уже на
        # уровне БД (NOT NULL) с 500 вместо валидационной 422.
        raise ValueError(
            f"phone format is invalid; valid example :: +375(22)222-22-22, {value}"
        )
