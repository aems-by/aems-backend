from typing import TYPE_CHECKING

from pydantic import EmailStr
from sqlalchemy import Column, DateTime, Integer, String, Boolean
from sqlalchemy.orm import Mapped, relationship

from db.database import Base

if TYPE_CHECKING:
    from db.models.token import Token
    from db.models.event import Event
    from db.models.team import Team
    from db.models.participant import Participant
    from db.models.nomination_event import NominationEvent
    from db.models.match import Match
    from db.models.nomination import Nomination
    from db.models.annotations import Annotation
    from db.models.reset_token import ResetToken


class User(Base):
    __tablename__ = "users"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    email: EmailStr = Column(String, unique=True, nullable=False)
    hashed_password: str = Column(String, nullable=False)
    first_name: str = Column(String, nullable=False)
    second_name: str = Column(String, nullable=False)
    third_name: str = Column(String, nullable=False)
    phone: str = Column(String, nullable=False)
    educational_institution: str | None = Column(String, nullable=True)
    role: str = Column(String, nullable=False)

    is_approved: bool = Column(Boolean, default=True, nullable=False)
    # Пользователь подтвердил почту одноразовым кодом
    email_verified: bool = Column(Boolean, default=False, nullable=False)

    # Юридические согласия (законодательство РБ): обработка персональных
    # данных и пользовательское соглашение — фиксируются при регистрации.
    personal_data_consent: bool = Column(Boolean, default=False, nullable=False)
    user_agreement_accepted: bool = Column(Boolean, default=False, nullable=False)
    consent_given_at = Column(DateTime, nullable=True)

    # Блокировка администратором: заблокированный не может войти ни по
    # паролю, ни по ключу; в профиле видно, кто и почему заблокировал.
    is_blocked: bool = Column(Boolean, default=False, nullable=False)
    blocked_reason: str | None = Column(String, nullable=True)
    blocked_by: int | None = Column(Integer, nullable=True)
    # имя блокирующего админа храним дублирующим полем — в списке
    # пользователей оно отдаётся без join'а и не меняется при
    # переименовании админа (историческая запись о блокировке)
    blocked_by_name: str | None = Column(String, nullable=True)
    blocked_at = Column(DateTime, nullable=True)

    condemned_matches: Mapped[list["Match"]] = relationship(
        "Match", back_populates="last_result_creator"
    )
    tokens: Mapped[list["Token"]] = relationship("Token", back_populates="owner")
    events: Mapped[list["Event"]] = relationship(
        "Event", back_populates="owner", cascade="all, delete", passive_deletes=True
    )
    nominations: Mapped[list["Nomination"]] = relationship(
        "Nomination",
        back_populates="owner",
        cascade="all, delete",
        passive_deletes=True,
    )
    annotations: Mapped[list["Annotation"]] = relationship(
        "Annotation", back_populates="owner"
    )
    created_teams: Mapped[list["Team"]] = relationship("Team", back_populates="creator")
    participants: Mapped[list["Participant"]] = relationship(
        "Participant", back_populates="creator"
    )
    judged_events: Mapped[list["NominationEvent"]] = relationship(
        "NominationEvent",
        back_populates="judges",
        secondary="nomination_event_judge",
        cascade="all, delete",
        passive_deletes=True,
    )
    reset_tokens: Mapped[list["ResetToken"]] = relationship(
        "ResetToken", back_populates="user"
    )
