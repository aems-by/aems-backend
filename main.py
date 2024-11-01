import logging
import os
from contextlib import asynccontextmanager

from starlette.staticfiles import StaticFiles

from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import get_settings
from db import database
from routes.annotation.annotation import annotation
from routes.auth.auth import auth
from routes.criteria.criteria import criteria
from routes.equipment.equipment import equipment
from routes.event.events import events
from routes.match.match import match
from routes.nomination.nomination import nominations
from routes.nomination_event.nomination_event import nomination_event
from routes.nomination_event_judge.nomination_event_judge import nomination_event_judge
from routes.participant.participants import participants
from routes.race_round.race_round import race_rounds
from routes.software.software import software
from routes.team.teams import teams
from routes.team_nomination_event.team_nomination_event import team_nomination_event
from routes.team_participant.team_participant import team_participant
from routes.team_participant_nomination_event.team_participant_nomination_event import (
    team_participant_nomination_event,
)
from routes.tournaments.tournaments import tournaments
from routes.user.users import users
from routes.feedback.feedback import feedback
from routes.system_notice.system_notice import system_notice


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


settings = get_settings()

app = FastAPI()


database.Base.metadata.create_all(bind=database.engine)

origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "https://localhost:3000",
    "https://127.0.0.1:3000",
    "http://localhost:3001",
    "http://127.0.0.1:3001",
    "http://127.0.0.1:9000",
    "https://robin-zubronok.netlify.app/",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def main():
    return {"message": "hello world test"}


app.include_router(auth)
app.include_router(events)
app.include_router(nominations)
app.include_router(participants)
app.include_router(teams)
app.include_router(team_nomination_event)
app.include_router(team_participant)
app.include_router(team_participant_nomination_event)
app.include_router(users)
app.include_router(nomination_event_judge)
app.include_router(tournaments)
app.include_router(nomination_event)
app.include_router(match)
app.include_router(race_rounds)
app.include_router(annotation)
app.include_router(criteria)
app.include_router(software)
app.include_router(equipment)
app.include_router(feedback)
app.include_router(system_notice)

app.mount(
    "/static/images", StaticFiles(directory="static/images"), name="static/images"
)
app.mount("/static/files", StaticFiles(directory="static/files"), name="static/files")


if __name__ == "__main__":
    os.system("alembic upgrade head")
    os.system("uvicorn main:app --host 0.0.0.0 --port 8000 --root-path /backend")
