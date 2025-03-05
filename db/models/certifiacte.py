from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, relationship
from datetime import datetime

from db.database import Base


class Certificate(Base):
    __tablename__ = "certificate"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    event_name: str = Column(String, nullable=False)
    nomination_name: str = Column(String, nullable=False)
    event_start_date: datetime = Column(DateTime, nullable=False)
    event_end_date: datetime = Column(DateTime, nullable=True)

    participant_educational_institution: str = Column(String, nullable=False)
    participant_id: int = Column(Integer, ForeignKey("participant.id"), nullable=False)

    organizers: Mapped[list["Organizers"]] = relationship(
        "Organizer",
        secondary="certificate_organizer",
        back_populates="certificates",
    )
