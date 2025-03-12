from typing import TYPE_CHECKING

from sqlalchemy import Column, Integer, ForeignKey, Boolean
from sqlalchemy.orm import relationship, Mapped

from db.database import Base

if TYPE_CHECKING:
    from db.models.group import Group
    from db.models.bracket import Bracket
    from db.models.team import Team
    from db.models.user import User


class Match(Base):
    __tablename__ = "match"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    team1_id: int = Column(Integer, ForeignKey("team.id"), nullable=True)
    team1: Mapped["Team"] = relationship("Team", foreign_keys="[Match.team1_id]", lazy="selectin")

    team2_id: int = Column(Integer, ForeignKey("team.id"), nullable=True)
    team2: Mapped["Team"] = relationship("Team", foreign_keys="[Match.team2_id]", lazy="selectin")

    team1_score: int = Column(Integer, nullable=False, default=0)
    team2_score: int = Column(Integer, nullable=False, default=0)

    winner_id: int = Column(Integer, ForeignKey("team.id"))
    winner: Mapped["Team"] = relationship("Team", foreign_keys="[Match.winner_id]", lazy="selectin")

    last_result_creator_id: int = Column(
        Integer, ForeignKey("users.id"), nullable=True, default=None
    )
    last_result_creator: Mapped["User"] = relationship(
        "User", back_populates="condemned_matches", lazy="selectin"
    )

    group_id: int = Column(
        Integer, ForeignKey("tournament_group.id", ondelete="CASCADE"), nullable=True
    )
    group: Mapped["Group"] = relationship("Group", back_populates="matches", lazy="selectin")

    match_queue_number: int = Column(Integer, nullable=True)

    bracket_id: int = Column(
        Integer, ForeignKey("tournament_bracket.id", ondelete="CASCADE"), nullable=True
    )
    bracket: Mapped["Bracket"] = relationship(
        "Bracket",
        back_populates="matches",
        lazy="selectin"
    )

    next_bracket_match_id: int = Column(Integer, ForeignKey("match.id"), nullable=True)
    next_bracket_match: Mapped["Match"] = relationship("Match", remote_side=[id], lazy="selectin")
