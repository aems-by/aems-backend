import datetime

from pydantic import BaseModel, field_validator


class EventUpdateSchema(BaseModel):
    id: int

    new_name: str
    new_date: datetime.date

    @field_validator("new_date")
    def validate_new_date(cls, value: str):
        try:
            datetime.datetime.fromisoformat(value)
        except Exception:
            raise ValueError(
                "invalid date format, valid is iso8601 2011-08-12T20:17:46.384Z"
            )
