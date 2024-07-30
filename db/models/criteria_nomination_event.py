from typing import TYPE_CHECKING

from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from db.database import Base

if TYPE_CHECKING:
    pass


class CriteriaNominationEvent(Base):
    __tablename__ = "criteria_nomination_event"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    name: str = Column(String, nullable=False)
    max_score: int = Column(Integer, nullable=False)

    criteria_id: Mapped[int] = mapped_column(ForeignKey("criteria.id"))
    nomination_event_id: Mapped[int] = mapped_column(ForeignKey("nomination_event.id"))
