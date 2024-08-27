from pydantic import BaseModel
from pydantic_core import Url


class NominationEventByIdUpdateSchema(BaseModel):
    reglament: Url | None = None
