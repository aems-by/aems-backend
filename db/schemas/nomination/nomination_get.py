from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator


class NominationGetSchema(BaseModel):
    id: int
    name: str = Field()

    reglament: str | None = None
    participant_count: int | None = None
    kind: str | None = None

    class Config:
        from_attributes = True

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
