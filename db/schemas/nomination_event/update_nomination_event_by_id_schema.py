from urllib.parse import urlparse

from pydantic import BaseModel, field_validator


class NominationEventByIdUpdateSchema(BaseModel):
    nomination_name: str | None = None
    reglament: str | None = None
    judges_ids: list[int] | None = None

    @field_validator("reglament")
    def validate_reglament(cls, value: str):
        if value is not None:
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
