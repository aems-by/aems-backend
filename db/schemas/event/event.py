import datetime

import dateutil.parser
from pydantic import BaseModel, Field, field_validator


class EventSchema(BaseModel):
    id: int
    name: str = Field(min_length=5)
    date: str = "2011-08-12T20:17:46.384+02:00"

    class Config:
        from_attributes = True

    @field_validator("date")
    def validate_date(cls, value: str):
        try:
            dateutil.parser.isoparse(value)
        except Exception:
            raise ValueError(
                "Incorrect date format, correct is iso8601 - 2011-08-12T20:17:46.384Z"
            )
        return value
