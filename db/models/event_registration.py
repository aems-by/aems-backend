from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    Column,
    Integer,
    String,
    ForeignKey,
    DateTime,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, relationship

from db.database import Base

if TYPE_CHECKING:
    from db.models.event import Event


class EventRegistration(Base):
    """Заявка на участие в мероприятии (событие без компетенций).

    Хранятся только данные заявки: карточка Participant при регистрации
    не создаётся.
    """

    __tablename__ = "event_registration"

    STATUS_NEW = "new"
    STATUS_CONFIRMED = "confirmed"
    STATUS_REJECTED = "rejected"
    # участник отозвал заявку сам (со страницы проверки регистрации)
    STATUS_CANCELLED = "cancelled"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    event_id: int = Column(
        Integer, ForeignKey("event.id", ondelete="CASCADE"), nullable=False
    )

    full_name: str = Column(String, nullable=False)
    email: str = Column(String, nullable=False)

    status: str = Column(String, nullable=False, default=STATUS_NEW)
    # ответы на кастомные поля формы: JSON вида {"key": "value"}
    answers: str = Column(Text, nullable=False, default="{}")

    # обязательные согласия при публичной регистрации: обработка ПД и
    # правила портала. Хранятся отдельными колонками — не попадают в
    # состав полей формы (не экспортируются как поля и не показываются
    # в редакторе полей мероприятия)
    personal_data_consent: bool = Column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    portal_rules_consent: bool = Column(
        Boolean, nullable=False, default=False, server_default="false"
    )

    created_at: datetime = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at: datetime = Column(
        DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    event: Mapped["Event"] = relationship("Event", back_populates="registrations")

    __table_args__ = (
        UniqueConstraint("event_id", "email", name="_event_id__email"),
    )
