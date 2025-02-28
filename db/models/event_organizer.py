from sqlalchemy import Column, Integer, ForeignKey, UniqueConstraint
from db.database import Base


class EventOrganizer(Base):
    __tablename__ = "event_organizer"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    event_id: int = Column(Integer, ForeignKey("event.id"), primary_key=True)
    organizer_id: int = Column(Integer, ForeignKey("organizer.id"), primary_key=True)

    __table_args__ = (
        UniqueConstraint("event_id", "organizer_id", name="_event_id__organizer_id"),
    )
