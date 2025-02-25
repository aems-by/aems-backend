import asyncio
import base64
from collections import Counter
from datetime import datetime
from random import randint, shuffle
from time import time
from typing import cast, Optional
import re

import rsa
from pydantic import BaseModel, EmailStr, field_validator
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from db.crud.user.user import pwd_context
from db.database import settings, SessionLocal
from sqlalchemy import and_, not_, select, text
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
from db.models.reset_token import ResetToken

from db.models.requests import Request
from db.models.responses import Response
from db.schemas.event.event_level import EventLevel
from db.schemas.event.event_update import EventUpdateSchema

from generated_code.generate_helper import generate_request

from sqlalchemy.orm import sessionmaker


db = SessionLocal()

with open("public.pem", "rb") as f:
    public_key = rsa.PublicKey.load_pkcs1(f.read())

print(base64.b64encode(rsa.encrypt(b"7689462", public_key)).decode())
print("test#2")
r = db.query(Request).join(Request.response).filter(Response.status == "500").all()
# r.response
