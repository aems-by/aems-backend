from urllib.parse import urlparse

from pydantic import BaseModel, field_validator


class NominationEventByIdUpdateSchema(BaseModel):
    reglament: str | None = None

    @field_validator("reglament")
    def validate_unique_phone_number(cls, value: str):

        try:
            result = urlparse(value)
            if all([result.scheme, result.netloc]):
                return
            else:
                raise ValueError
        except ValueError:
            raise ValueError(f"{value}, is not valid url")
