from pydantic import BaseModel


class ResetTokenDecodedSchema(BaseModel):
    user_id: int
    exp: int
