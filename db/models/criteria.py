from typing import TYPE_CHECKING

from sqlalchemy import Column, Integer, String, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, relationship

from db.database import Base

if TYPE_CHECKING:
    from db.models.nomination_event import NominationEvent
    from db.models.team import Team


class Criteria(Base):
    __tablename__ = "criteria"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    name: str = Column(String, unique=False, nullable=False)
    max_score: int = Column(Integer, unique=False, nullable=False)

    teams: Mapped[list["Team"]] = relationship(
        "Team",
        back_populates="criterias",
        secondary="criteria_team",
        lazy="selectin"
    )

    nomination_event_id: int = Column(
        Integer, ForeignKey("nomination_event.id", ondelete="CASCADE"), nullable=False
    )
    nomination_event: Mapped["NominationEvent"] = relationship(
        "NominationEvent",
        back_populates="criterias",
        foreign_keys="[Criteria.nomination_event_id]",
        lazy="selectin"
    )

    __table_args__ = (
        UniqueConstraint(
            "name", "nomination_event_id", name="_name__nomination_event_id"
        ),
    )
