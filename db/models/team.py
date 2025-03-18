from typing import TYPE_CHECKING

from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import Mapped, relationship

from db.database import Base


if TYPE_CHECKING:
    from db.models.user import User
    from db.models.participant import Participant
    from db.models.group import Group
    from db.models.bracket import Bracket
    from db.models.race_round import RaceRound
    from db.models.criteria import Criteria


class Team(Base):
    __tablename__ = "team"

    id: int = Column(Integer, primary_key=True)
    name: str = Column(String, nullable=False)

    creator_id: int = Column(Integer, ForeignKey("users.id"), nullable=False)

    creator: Mapped["User"] = relationship("User", back_populates="created_teams")

    participants: Mapped[list["Participant"]] = relationship(
        "Participant", back_populates="teams", secondary="team_participant", lazy="selectin"
    )

    groups: Mapped[list["Group"]] = relationship(
        "Group", back_populates="teams", secondary="group_team", lazy="selectin"
    )

    brackets: Mapped[list["Bracket"]] = relationship(
        "Bracket", back_populates="teams", secondary="bracket_team", lazy="selectin"
    )

    race_rounds: Mapped[list["RaceRound"]] = relationship(
        "RaceRound", back_populates="team", lazy="selectin"
    )
    criterias: Mapped[list["Criteria"]] = relationship(
        "Criteria", back_populates="teams", secondary="criteria_team", lazy="selectin"
    )
