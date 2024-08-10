import re

import dateutil.parser
from pydantic import BaseModel, EmailStr, field_validator


class ParticipantCreateSchema(BaseModel):
    email: EmailStr
    first_name: str
    second_name: str
    third_name: str | None
    region: str
    birth_date: str = "2011-08-12T20:17:46.384Z"
    educational_institution: str
    additional_educational_institution: str | None
    supervisor_first_name: str
    supervisor_second_name: str
    supervisor_third_name: str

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
