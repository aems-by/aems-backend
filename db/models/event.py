from typing import TYPE_CHECKING

from pydantic import EmailStr
from sqlalchemy import Column, Integer, String, ForeignKey, Boolean
from sqlalchemy.orm import Mapped, relationship

from db.database import Base
from db.models.event_organizer import EventOrganizer
from db.schemas.event.event_level import EventLevel

if TYPE_CHECKING:
    from db.models.user import User
    from db.models.organizer import Organizer
    from db.models.nomination import Nomination
    from db.models.event_form_field import EventFormField
    from db.models.event_registration import EventRegistration


class Event(Base):
    __tablename__ = "event"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    name: str = Column(String, unique=True, nullable=False)

    logo_path: str = Column(String, nullable=True)
    participant_question_email: EmailStr = Column(
        String, nullable=False, default="info@aems.by"
    )
    event_place: str = Column(String, nullable=False, default="Minsk")
    event_rules: str = Column(String, nullable=False, default="not specified")

    registration_start_date: str = Column(
        String, nullable=False, default="2011-08-12T20:17:46.384Z"
    )
    registration_finish_date: str = Column(
        String, nullable=False, default="2050-08-12T20:17:46.384Z"
    )

    holding_start_date: str = Column(
        String, nullable=False, default="2011-08-12T20:17:46.384Z"
    )
    holding_finish_date: str = Column(
        String, nullable=False, default="2050-08-12T20:17:46.384Z"
    )

    published: bool = Column(Boolean, nullable=False, default=True)

    # тип события: "competition" (соревнование, есть компетенции) |
    # "registration" (мероприятие — только регистрация участников)
    event_type: str = Column(String, nullable=False, default="competition")

    # для event_type == "registration": как принимать заявки —
    # "auto" (подтверждать сразу) | "manual" (организатор подтверждает сам)
    registration_mode: str = Column(String, nullable=False, default="auto")

    # лимит мест на мероприятии; None — без лимита
    capacity_limit: int = Column(Integer, nullable=True, default=None)

    # показывать ли на карточке бейдж «Публичная регистрация»
    # (только для event_type == "registration"; выбор создателя)
    show_registration_tag: bool = Column(Boolean, nullable=False, default=True)

    event_level: str = Column(String, nullable=False, default=EventLevel.other)

    description: str = Column(String, nullable=False, default="no description")
    participation_needs: str = Column(String, nullable=False, default="no needs")

    owner_id: int = Column(Integer, ForeignKey("users.id"), nullable=False)

    owner: Mapped[list["User"]] = relationship("User", back_populates="events")
    organizers: Mapped[list["Organizer"]] = relationship(
        "Organizer",
        back_populates="events",
        secondary=EventOrganizer.__tablename__,
    )
    nominations: Mapped[list["Nomination"]] = relationship(
        "Nomination",
        back_populates="events",
        secondary="nomination_event",
        cascade="all, delete",
        passive_deletes=True,
    )
    form_fields: Mapped[list["EventFormField"]] = relationship(
        "EventFormField",
        back_populates="event",
        cascade="all, delete",
        passive_deletes=True,
        order_by="EventFormField.sort_order",
    )
    registrations: Mapped[list["EventRegistration"]] = relationship(
        "EventRegistration",
        back_populates="event",
        cascade="all, delete",
        passive_deletes=True,
    )
