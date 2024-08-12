import base64
from typing import cast
import re

import rsa
from pydantic import BaseModel, EmailStr, field_validator

from db.database import SessionLocal
from sqlalchemy import and_, not_
from itertools import combinations

from db.models.annotations import Annotation
from db.models.bracket import Bracket
from db.models.bracket_team import BracketTeam
from db.models.criteria import Criteria
from db.models.criteria_team import CriteriaTeam
from db.models.equipment import Equipment
from db.models.event import Event
from db.models.group import Group
from db.models.group_team import GroupTeam
from db.models.match import Match
from db.models.nomination import Nomination
from db.models.nomination_event import NominationEvent
from db.models.nominatuin_event_judge import NominationEventJudge
from db.models.participant import Participant
from db.models.race_round import RaceRound
from db.models.software import Software
from db.models.team import Team
from db.models.team_participant import TeamParticipant
from db.models.team_participant_nomination_event import TeamParticipantNominationEvent
from db.models.team_participant_nomination_event_equipment import (
    TeamParticipantNominationEventEquipment,
)
from db.models.team_participant_nomination_event_software import (
    TeamParticipantNominationEventSoftware,
)
from db.models.token import Token
from db.models.user import User
from db.schemas.event.event_level import EventLevel
from db.schemas.event.event_update import EventUpdateSchema

db = SessionLocal()


class EventCreateSchema(BaseModel):

    name: str

    logo_path: str  # FILE
    participant_question_email: EmailStr
    event_place: str
    event_rules: str  # FILE

    registration_start_date: str
    registration_finish_date: str

    holding_start_date: str
    holding_finish_date: str

    published: bool

    event_level: str

    description: str
    participation_needs: str

    class Config:
        from_attributes = True

    @field_validator(
        "registration_start_date",
        "registration_finish_date",
        "registration_start_date",
        "registration_finish_date",
    )
    def validate_date(cls, value: str):
        regex = (
            r"^(-?(?:[1-9][0-9]*)?[0-9]{4})-(1[0-2]|0[1-9])-(3[01]|0[1-9]|[12][0-9])T(2[0-3]|[01][0-9]):([0-5]["
            r"0-9]):([0-5][0-9])(\.[0-9]+)?(Z|[+-](?:2[0-3]|[01][0-9]):[0-5][0-9])?$"
        )
        match_iso8601 = re.compile(regex).match
        if match_iso8601(value) is None:
            raise ValueError(
                "Incorrect date format, correct is iso8601 - 2011-08-12T20:17:46.384Z"
            )
        return value


event_data = EventUpdateSchema(
    id=1,
    name="test",
    logo_path="/",
    participant_question_email="test@mail.ru",
    event_place="Minsk",
    registration_start_date="2011-08-12T20:17:46.384Z",
    registration_finish_date="2011-08-12T20:17:46.384Z",
    holding_start_date="2011-08-12T20:17:46.384Z",
    holding_finish_date="2011-08-12T20:17:46.384Z",
    published=True,
    event_level=EventLevel.other,
    description="no description",
    participation_needs="no needs",
)

event_db = db.query(Event).first()

for var, value in vars(event_data).items():
    setattr(event_db, var, value) if value else getattr(event_db, var)
