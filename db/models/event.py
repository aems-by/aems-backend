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


class Event(Base):
    __tablename__ = "event"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    name: str = Column(String, unique=True, nullable=False)

    logo_path: str = Column(String, nullable=True)
    participant_question_email: EmailStr = Column(
        String, nullable=False, default="test@mail.ru"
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

    event_level: str = Column(String, nullable=False, default=EventLevel.other)

    description: str = Column(String, nullable=False, default="no description")
    participation_needs: str = Column(String, nullable=False, default="no needs")

    owner_id: int = Column(Integer, ForeignKey("users.id"), nullable=False)

    owner: Mapped[list["User"]] = relationship("User", back_populates="events", lazy="selectin")
    organizers: Mapped[list["Organizer"]] = relationship(
        "Organizer",
        back_populates="events",
        secondary=EventOrganizer.__tablename__,
        lazy="selectin"
    )
    nominations: Mapped[list["Nomination"]] = relationship(
        "Nomination",
        back_populates="events",
        secondary="nomination_event",
        cascade="all, delete",
        passive_deletes=True, 
        lazy="selectin"
    )
