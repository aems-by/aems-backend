from pyisemail import is_email
from pydantic import Field, field_validator

from db.schemas.user.user import UserSchema
from db.schemas.user.user_role import UserRole


class UserRegisterSchema(UserSchema):
    role: str = Field(default=UserRole.judge)
    password: str = Field(min_length=7)

    @field_validator("email")
    def validate_email(cls, value: str):
        if not is_email(value, check_dns=True):
            raise ValueError(
                "Incorrect email format"
            )
        return value
