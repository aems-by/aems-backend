import re

from pydantic import BaseModel, field_validator, EmailStr


class EventCreateSchema(BaseModel):

    name: str

    logo_path: str  # FILE
    participant_question_email: EmailStr
    event_place: str
    event_rules: str  # FILE

    registration_start_date: str
    registration_finish_date: str

    holding_start_date: str
    holding_finish_date: str

    published: bool

    event_level: str

    description: str
    participation_needs: str

    class Config:
        from_attributes = True

    @field_validator(
        "registration_start_date",
        "registration_finish_date",
        "registration_start_date",
        "registration_finish_date",
    )
    @classmethod
    def validate_date(cls, value: str):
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
