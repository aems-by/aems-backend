from typing import TYPE_CHECKING

from sqlalchemy import Column, Integer, ForeignKey, UniqueConstraint
from sqlalchemy.orm import mapped_column, Mapped

from db.database import Base

class CriteriaJudge(Base):
    __tablename__ = "criteria_judge"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    score: int = Column(Integer, unique=False, nullable=True)

    judge_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    team_id: Mapped[int] = mapped_column(ForeignKey("team.id", ondelete="CASCADE"))
    criteria_id: Mapped[int] = mapped_column(ForeignKey("criteria.id", ondelete="CASCADE"))

    __table_args__ = (
    UniqueConstraint("team_id", "criteria_id", "judge_id", name="_team_id__criteria_id__judge_id"),
)