import re

import dateutil.parser
from pydantic import BaseModel, EmailStr, field_validator


class ParticipantGetSchema(BaseModel):
    id: int
    email: EmailStr
    first_name: str
    second_name: str
    third_name: str | None
    region: str
    birth_date: str
    is_verified: bool
    # создатель записи: по нему фронт отличает своих участников
    # от чужих (бейдж «Создан другим пользователем»)
    creator_id: int | None = None
    # служебные бейджи (иконки на карточке): список из bug | team | code | heart
    badges: list[str] | None = None

    class Config:
        from_attributes = True

    @field_validator("birth_date")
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
