from datetime import date
from typing import TYPE_CHECKING

from sqlalchemy import Column, String, ForeignKey, Integer, Date
from sqlalchemy.orm import relationship, Mapped

from db.database import Base

if TYPE_CHECKING:
    from db.models.participant import Participant


class VerificationToken(Base):
   __tablename__ = "verification_token"

   id: int = Column(Integer, primary_key=True, autoincrement=True)

   verification_token: str = Column(String, unique=True)
   expiration_date: date = Column(Date, nullable=False)

   participant_id: int = Column(Integer, ForeignKey("participant.id"), nullable=False)
   participant: Mapped["Participant"] = relationship("Participant", back_populates="verification_tokens", lazy="selectin")
