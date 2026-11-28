from typing import TYPE_CHECKING

from sqlalchemy import Column, Integer, String, ForeignKey, Boolean, Text
from sqlalchemy.orm import Mapped, relationship

from db.database import Base

if TYPE_CHECKING:
    from db.models.event import Event


class EventFormField(Base):
    """Поле публичной формы регистрации на мероприятие (только мероприятие).

    Системные поля (Фамилия/Имя/Отчество/Почта) создаются при создании
    мероприятия с is_system=True: их нельзя удалить или переименовать.
    """

    __tablename__ = "event_form_field"

    TYPE_TEXT = "text"
    TYPE_TEXTAREA = "textarea"
    TYPE_NUMBER = "number"
    TYPE_DATE = "date"
    TYPE_SELECT = "select"
    TYPE_CHECKBOX = "checkbox"
    TYPE_FILE = "file"
    # белорусский формат: 80XXXXXXXXX или 375XXXXXXXXX (11/12 цифр)
    TYPE_PHONE = "phone"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    event_id: int = Column(
        Integer, ForeignKey("event.id", ondelete="CASCADE"), nullable=False
    )

    key: str = Column(String, nullable=False)
    label: str = Column(String, nullable=False)
    hint: str = Column(String, nullable=True, default="")
    field_type: str = Column(String, nullable=False, default=TYPE_TEXT)
    required: bool = Column(Boolean, nullable=False, default=False)
    # варианты для field_type == "select" (через перевод строки)
    options: str = Column(Text, nullable=True, default="")
    sort_order: int = Column(Integer, nullable=False, default=0)
    is_system: bool = Column(Boolean, nullable=False, default=False)

    event: Mapped["Event"] = relationship("Event", back_populates="form_fields")
