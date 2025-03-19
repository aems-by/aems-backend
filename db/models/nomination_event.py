from typing import TYPE_CHECKING

from sqlalchemy import Column, Integer, ForeignKey, Boolean, String, UniqueConstraint, DateTime
from sqlalchemy.orm import mapped_column, Mapped, relationship

from datetime import datetime
from db.database import Base
from db.schemas.nomination_event.nomination_event_type import NominationEventType

if TYPE_CHECKING:
    from db.models.team_participant import TeamParticipant
    from db.models.user import User
    from db.models.group import Group
    from db.models.bracket import Bracket
    from db.models.race_round import RaceRound
    from db.models.criteria import Criteria
    from db.models.nomination import Nomination

class NominationEvent(Base):
    __tablename__ = "nomination_event"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    event_id: Mapped[int] = mapped_column(ForeignKey("event.id", ondelete="CASCADE"))
    nomination_id: Mapped[int] = mapped_column(
        ForeignKey("nomination.id", ondelete="CASCADE")
    )

    registration_finished: bool = Column(Boolean, nullable=False, default=False)
    tournament_started: bool = Column(Boolean, nullable=False, default=False)
    type: NominationEventType = Column(
        String, nullable=False, default=NominationEventType.olympic
    )

    group_stage_finished: bool = Column(Boolean, nullable=False, default=False)
    play_off_stage_finished: bool = Column(Boolean, nullable=False, default=False)

    race_round_stage_finished: bool = Column(Boolean, nullable=False, default=False)
    criteria_stage_finished: bool = Column(Boolean, nullable=False, default=False)

    group_stage_finished_datetime: Mapped[datetime] = mapped_column(DateTime, nullable=True)
    stage_finished_datetime: Mapped[datetime] = mapped_column(DateTime, nullable=True)

    reglament: str = Column(String, nullable=False, default="no reglament")

    groups: Mapped[list["Group"]] = relationship(
        "Group",
        back_populates="nomination_event",
        cascade="all, delete",
        passive_deletes=True,
        lazy="selectin"
    )
    bracket: Mapped["Bracket"] = relationship(
        "Bracket",
        back_populates="nomination_event",
        cascade="all, delete",
        passive_deletes=True,
        lazy="selectin"
    )

    judges: Mapped[list["User"]] = relationship(
        "User",
        back_populates="judged_events",
        secondary="nomination_event_judge",
        cascade="all, delete",
        passive_deletes=True,
        lazy="selectin"
    )

    team_participants: Mapped[list["TeamParticipant"]] = relationship(
        "TeamParticipant",
        back_populates="nomination_events",
        secondary="team_participant_nomination_event",
        cascade="all, delete",
        passive_deletes=True,
        lazy="selectin"
    )

    criterias: Mapped[list["Criteria"]] = relationship(
        "Criteria",
        back_populates="nomination_event",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin"
    )

    race_round_amount: int = Column(Integer, nullable=True)
    race_rounds: Mapped[list["RaceRound"]] = relationship(
        "RaceRound",
        back_populates="nomination_event",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin"
    )

    nomination: Mapped["Nomination"] = relationship(
        "Nomination", back_populates="nomination_events", lazy="selectin"
    )

    __table_args__ = (
        UniqueConstraint("event_id", "nomination_id", name="_event_id__nomination_id"),
    )
