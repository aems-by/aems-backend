import re

from pydantic import BaseModel, field_validator, EmailStr

from db.schemas.organizer.organizer import OrganizerSchema


class EventUpdateSchema(BaseModel):
    id: int

    name: str | None = None

    participant_question_email: EmailStr | None = None
    event_place: str | None = None

    registration_start_date: str | None = None
    registration_finish_date: str | None = None

    holding_start_date: str | None = None
    holding_finish_date: str | None = None

    published: bool | None = None

    event_type: str | None = None
    registration_mode: str | None = None
    capacity_limit: int | None = None
    show_registration_tag: bool | None = None

    event_level: str | None = None

    description: str | None = None
    participation_needs: str | None = None

    organizers: list[OrganizerSchema] | None = None

    class Config:
        from_attributes = True

    @field_validator(
        "registration_start_date",
        "registration_finish_date",
        "registration_start_date",
        "registration_finish_date",
    )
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
