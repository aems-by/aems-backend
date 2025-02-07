from pyisemail import is_email
from pydantic import Field, field_validator

from db.schemas.user.user import UserSchema


class UserCreateSchema(UserSchema):
    password: str = Field(min_length=7)
    is_approved: bool = Field(default=True)

    @field_validator("email")
    def validate_email(cls, value: str):
        if not is_email(value, check_dns=True):
            raise ValueError(
                "Incorrect email format"
            )
        return value
