from typing import TYPE_CHECKING

from sqlalchemy import Column, Integer, ForeignKey, UniqueConstraint
from sqlalchemy.orm import mapped_column, Mapped

from db.database import Base

if TYPE_CHECKING:
    pass


class CriteriaTeam(Base):
    __tablename__ = "criteria_team"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    score: int = Column(Integer, unique=False, nullable=True)

    team_id: Mapped[int] = mapped_column(ForeignKey("team.id", ondelete="CASCADE"))
    criteria_id: Mapped[int] = mapped_column(
        ForeignKey("criteria.id", ondelete="CASCADE")
    )

    __table_args__ = (
        UniqueConstraint("team_id", "criteria_id", name="_team_id__criteria_id"),
    )
