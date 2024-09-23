import re

from pydantic import BaseModel, EmailStr, Field, field_validator


class EditUserSchema(BaseModel):

    current_password: str | None = Field(min_length=7, default=None)
    new_password: str | None = Field(min_length=7, default=None)
    new_password_retyped: str | None = Field(min_length=7, default=None)

    email: EmailStr | None = None
    first_name: str | None = None
    second_name: str | None = None
    third_name: str | None = None
    phone: str | None = None
    educational_institution: str | None = None

    class Config:
        from_attributes = True

    @field_validator("phone")
    def validate_unique_phone_number(cls, value: str):
        if value is None:
            return value
        pattern = re.compile(r"^\+\d{3}\(\d{2}\)\d{3}-\d{2}-\d{2}$")
        if pattern.match(value) is not None:
            return value
        raise ValueError(
            f"phone format is invalid; valid example :: +375(22)222-22-22, {value}"
        )
