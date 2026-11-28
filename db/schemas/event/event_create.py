import re

from pydantic import BaseModel, field_validator, EmailStr

from db.schemas.event.event_level import EventLevel


class EventCreateSchema(BaseModel):

    name: str = "string"

    participant_question_email: EmailStr = "info@aems.by"
    event_place: str = "Minsk"

    registration_start_date: str = "2011-08-12T20:17:46.384Z"
    registration_finish_date: str = "2011-08-12T20:17:46.384Z"

    holding_start_date: str = "2011-08-12T20:17:46.384Z"
    holding_finish_date: str = "2011-08-12T20:17:46.384Z"

    published: bool = True

    # "competition" (по умолчанию) | "registration" (мероприятие без компетенций)
    event_type: str = "competition"
    # для event_type == "registration": "auto" | "manual"
    registration_mode: str = "auto"
    # лимит мест; None/отсутствие — без лимита
    capacity_limit: int | None = None
    # бейдж «Публичная регистрация» на карточке (выбор создателя)
    show_registration_tag: bool = True

    event_level: str = EventLevel.other.value

    description: str = "no description"
    participation_needs: str = "no needs"

    organizers: list[str]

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
