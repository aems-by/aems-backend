from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import relationship, Mapped

from db.database import Base

if TYPE_CHECKING:
    from db.models.event import Event


class Appeal(Base):
    __tablename__ = "appeal"

    RECIPIENT_ADMIN = "admin"
    RECIPIENT_EVENT = "event"

    STATUS_NEW = "new"
    STATUS_ANSWERED = "answered"
    STATUS_CLOSED = "closed"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    # куда обращение: "admin" (администрация портала) | "event" (организатор мероприятия)
    recipient: str = Column(String, nullable=False, default=RECIPIENT_ADMIN)
    # заполнено только для recipient == "event"
    event_id: int = Column(
        Integer, ForeignKey("event.id", ondelete="SET NULL"), nullable=True
    )

    topic: str = Column(String, nullable=False)
    full_name: str = Column(String, nullable=False)
    phone: str = Column(String, nullable=True, default="")
    email: str = Column(String, nullable=False)
    text: str = Column(String, nullable=False)

    # владелец-автор (заполняется, если обращение создано авторизованным пользователем)
    user_id: int = Column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    status: str = Column(String, nullable=False, default=STATUS_NEW)
    created_at: datetime = Column(DateTime, nullable=False, default=datetime.utcnow)

    event: Mapped["Event | None"] = relationship("Event", lazy="joined")

    messages: Mapped[list["AppealMessage"]] = relationship(
        "AppealMessage",
        back_populates="appeal",
        cascade="all, delete-orphan",
        order_by="AppealMessage.created_at",
    )


class AppealMessage(Base):
    __tablename__ = "appeal_message"

    SENDER_AUTHOR = "author"
    SENDER_ADMIN = "admin"
    SENDER_JUDGE = "judge"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    appeal_id: int = Column(
        Integer, ForeignKey("appeal.id", ondelete="CASCADE"), nullable=False
    )
    sender_role: str = Column(String, nullable=False)
    sender_name: str = Column(String, nullable=True, default="")
    text: str = Column(String, nullable=False)
    created_at: datetime = Column(DateTime, nullable=False, default=datetime.utcnow)

    appeal: Mapped["Appeal"] = relationship("Appeal", back_populates="messages")
