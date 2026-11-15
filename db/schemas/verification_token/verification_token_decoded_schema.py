from pydantic import BaseModel


class VerificationTokenDecodedSchema(BaseModel):
    participant_id: int
    exp: int
