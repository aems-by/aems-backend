from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Column, String, ForeignKey, Integer, Date
from sqlalchemy.orm import relationship, Mapped

from db.database import Base

if TYPE_CHECKING:
    from db.models.user import User


class ResetToken(Base):
   __tablename__ = "reset_token"

   id: int = Column(Integer, primary_key=True, autoincrement=True)

   reset_token: str = Column(String, unique=True)
   expiration_date: date = Column(Date, nullable=False)

   user_id: int = Column(Integer, ForeignKey("users.id"), nullable=False)
   user: Mapped["User"] = relationship("User", back_populates="reset_tokens", lazy="selectin")
