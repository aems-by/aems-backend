from typing import TYPE_CHECKING

from pydantic import EmailStr
from sqlalchemy import Column, Integer, String, Date, ForeignKey, Boolean, JSON
from sqlalchemy.orm import relationship, Mapped

from db.database import Base


if TYPE_CHECKING:
    from db.models.user import User
    from db.models.team import Team


class Participant(Base):
    __tablename__ = "participant"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    email: EmailStr = Column(String, unique=True, nullable=False)
    first_name: str = Column(String, nullable=False)
    second_name: str = Column(String, nullable=False)
    third_name: str = Column(String, nullable=True)
    region: str = Column(String, nullable=False)
    birth_date: str = Column(String, nullable=False)
    photo_path: str = Column(String, nullable=True)
    is_verified: bool = Column(Boolean, nullable=False, server_default='False')
    # служебные бейджи участника (иконки после отчества на карточке):
    # список из bug | team | code | heart; [] — без бейджей.
    # Ставятся и меняются только администратором с адресом полного доступа
    badges: list = Column(JSON, nullable=False, server_default="[]")

    creator_id: int = Column(Integer, ForeignKey("users.id"), nullable=False)

    creator: Mapped["User"] = relationship("User", back_populates="participants")
    
    teams: Mapped[list["Team"]] = relationship(
        "Team", back_populates="participants", secondary="team_participant"
    )
    verification_tokens = relationship("VerificationToken", back_populates="participant")
