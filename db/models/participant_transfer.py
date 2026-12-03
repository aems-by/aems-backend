from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String

from db.database import Base


class ParticipantTransferCode(Base):
    """Одноразовый код передачи участника другому пользователю.

    Строка создаётся, когда отправитель запрашивает передачу (шаг 1),
    подтверждается введением кода (шаг 2) и удаляется после фактической
    передачи (шаг 3). Код хранится в виде bcrypt-хэша.
    """

    __tablename__ = "participant_transfer_code"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    participant_id: int = Column(
        Integer, ForeignKey("participant.id", ondelete="CASCADE"), nullable=False
    )
    sender_id: int = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    recipient_id: int = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )

    code_hash: str = Column(String, nullable=False)
    expires_at: datetime = Column(DateTime, nullable=False)
    attempts: int = Column(Integer, default=0, nullable=False)
    # код подтверждён — осталось только выполнить передачу
    verified_at: datetime | None = Column(DateTime, nullable=True)
    created_at: datetime = Column(DateTime, default=datetime.utcnow, nullable=False)
