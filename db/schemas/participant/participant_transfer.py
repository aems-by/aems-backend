from pydantic import BaseModel, EmailStr, Field


class ParticipantTransferCheckSchema(BaseModel):
    participant_id: int
    recipient_email: EmailStr


class ParticipantTransferVerifySchema(BaseModel):
    """Шаг 2: введённый одноразовый код."""

    participant_id: int
    code: str = Field(min_length=6, max_length=6)


class ParticipantTransferConfirmSchema(BaseModel):
    """Шаг 3: подтверждение «передать» после ввода кода."""

    participant_id: int
