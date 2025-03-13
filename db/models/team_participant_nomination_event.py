from typing import TYPE_CHECKING, Optional

from sqlalchemy import Column, Integer, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from db.database import Base

if TYPE_CHECKING:
    from db.models.software import Software
    from db.models.equipment import Equipment


class TeamParticipantNominationEvent(Base):
    __tablename__ = "team_participant_nomination_event"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    team_participant_id: Mapped["int"] = mapped_column(
        ForeignKey("team_participant.id", ondelete="CASCADE")
    )
    nomination_event_id: Mapped["int"] = mapped_column(
        ForeignKey("nomination_event.id", ondelete="CASCADE")
    )

    educational_institution: str = Column(String, nullable=False)
    additional_educational_institution: str = Column(String, nullable=True)

    supervisor_first_name: str = Column(String, nullable=False)
    supervisor_second_name: str = Column(String, nullable=False)
    supervisor_third_name: str = Column(String, nullable=False)

    softwares: Mapped[Optional[list["Software"]]] = relationship(
        "Software",
        back_populates="team_participants_nomination_events",
        secondary="team_participants_nomination_event_software",
        cascade="all, delete-orphan",
        single_parent=True,
        passive_deletes=True,
        lazy="selectin"
    )
    equipments: Mapped[Optional[list["Equipment"]]] = relationship(
        "Equipment",
        back_populates="team_participants_nomination_events",
        secondary="team_participants_nomination_event_equipment",
        cascade="all, delete-orphan",
        single_parent=True,
        passive_deletes=True,
        lazy="selectin"
    )
