from typing import TYPE_CHECKING
from sqlalchemy import Column, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, relationship
from db.database import Base
from db.models.event_organizer import EventOrganizer

if TYPE_CHECKING:
    from db.models.event import Event


class Organizer(Base):
    __tablename__ = "organizer"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    name: str = Column(String, unique=True, nullable=False)

    events: Mapped[list["Event"]] = relationship(
        "Event",
        secondary=EventOrganizer.__tablename__,
        back_populates="organizers",
    )
    certificates: Mapped[list["Certificate"]] = relationship(
        "Certificate",
        secondary="certificate_organizer",
        back_populates="organizers"
    )
