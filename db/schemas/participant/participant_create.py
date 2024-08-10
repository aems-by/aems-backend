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
    def validate_date(cls, value: str):
        try:
            dateutil.parser.isoparse(value)
        except Exception:
            raise ValueError(
                "Incorrect date format, correct is iso8601 - 2011-08-12T20:17:46.384Z"
            )
        return value
