import re

from pydantic import BaseModel, EmailStr, field_validator


class ParticipantUpdateSchema(BaseModel):
    id: int

    email: EmailStr | None = None
    first_name: str | None = None
    second_name: str | None = None
    third_name: str | None = None
    region: str | None = None
    birth_date: str | None = None

    class Config:
        from_attributes = True

    @field_validator("birth_date")
    def validate_birth_date(cls, value: str):
        if value is not None:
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
