from urllib.parse import urlparse

from pydantic import BaseModel, field_validator


class AppendNominationEventSchema(BaseModel):
    event_id: int
    nomination_name: str
    reglament: str = "https://noreglament.by"
    judges_ids: list[int]

    @field_validator("reglament")
    def validate_reglament(cls, value: str):

        try:
            result = urlparse(value)
            if all([result.scheme, result.netloc]) and result.scheme in [
                "http",
                "https",
            ]:
                return value
            raise ValueError
        except ValueError:
            raise ValueError(f"{value}, is not valid url")
