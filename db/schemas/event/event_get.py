from pydantic import BaseModel, EmailStr, field_validator
import re


class EventGetSchema(BaseModel):

    id: int
    name: str

    logo_path: str | None
    participant_question_email: EmailStr
    event_place: str
    event_rules: str

    registration_start_date: str
    registration_finish_date: str

    holding_start_date: str
    holding_finish_date: str

    published: bool

    event_type: str = "competition"
    registration_mode: str = "auto"
    capacity_limit: int | None = None
    show_registration_tag: bool = True

    event_level: str

    description: str
    participation_needs: str

    educational_institution: str | None = None

    # владелец мероприятия: по нему фронт отличает чужие мероприятия
    # (бейдж «Создан другим пользователем»)
    owner_id: int | None = None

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
