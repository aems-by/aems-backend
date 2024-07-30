from typing import TYPE_CHECKING

from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import Mapped, relationship

from db.database import Base

if TYPE_CHECKING:
    from db.models.nomination_event import NominationEvent


class Criteria(Base):
    __tablename__ = "criteria"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    name: str = Column(String, unique=False)

    nomination_events: Mapped[list["NominationEvent"]] = relationship(
        "NominationEvent",
        back_populates="criterias",
        secondary="criteria_nomination_event",
    )
