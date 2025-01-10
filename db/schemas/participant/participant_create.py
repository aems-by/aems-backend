import re
import dateutil.parser
from pyisemail import is_email

from pydantic import BaseModel, EmailStr, field_validator


class ParticipantCreateSchema(BaseModel):
    email: EmailStr
    first_name: str
    second_name: str
    third_name: str | None
    region: str
    birth_date: str = "2011-08-12T20:17:46.384Z"

    class Config:
        from_attributes = True

    @field_validator("birth_date")
    def validate_birth_date(cls, value: str):
        regex = (
            r"^(-?(?:[1-9][0-9]*)?[0-9]{4})-(1[0-2]|0[1-9])-(3[01]|0[1-9]|[12][0-9])T(2[0-3]|[01][0-9]):([0-5]["
            r"0-9]):([0-5][0-9])(\.[0-9]+)?(Z|[+-](?:2[0-3]|[01][0-9]):[0-5][0-9])?$"
        )
        match_iso8601 = re.compile(regex).match
        if match_iso8601(value) is None:
            raise ValueError(
                "Incorrect date format, correct is iso8601 - 2011-08-12T20:17:46.384Z"
            )
        return value

    @field_validator("email")
    def validate_email(cls, value: str):
        if not is_email(value, check_dns=True):
            raise ValueError(
                "Incorrect email format"
            )
        return value
