from pydantic import BaseModel
from pydantic_core import Url


class NominationEventByIdGetSchema(BaseModel):
    reglament: Url
