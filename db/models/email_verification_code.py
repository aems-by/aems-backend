from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String

from db.database import Base


class EmailVerificationCode(Base):
    """Одноразовый код подтверждения почты пользователя платформы."""

    __tablename__ = "email_verification_code"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    user_id: int = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    code_hash: str = Column(String, nullable=False)
    expires_at: datetime = Column(DateTime, nullable=False)
    attempts: int = Column(Integer, default=0, nullable=False)
    created_at: datetime = Column(DateTime, default=datetime.utcnow, nullable=False)
