from typing import cast
from sqlalchemy import ColumnElement, desc, or_, and_
from pydantic import EmailStr
from sqlalchemy.orm import Session

from db.models.match import Match
from db.models.participant import Participant
from db.models.team import Team
from db.models.team_participant import TeamParticipant
from db.schemas.participant.participant_create import ParticipantCreateSchema
from db.schemas.participant.participant_update import ParticipantUpdateSchema


def create_participant_db(
    db: Session, participant: ParticipantCreateSchema, creator_id: int
) -> type(Participant):
    participant_db = Participant(**participant.model_dump())
    participant_db.creator_id = creator_id
    team_db = Team(
        name=f"default_team_{participant.email}", creator_id=participant_db.creator_id
    )
    participant_db.teams.append(team_db)
    db.add(participant_db)
    db.add(team_db)
    db.commit()
    return participant_db


def get_participant_by_email_db(
    db: Session, email: EmailStr
) -> type(Participant) | None:
    participant_db = (
        db.query(Participant)
        .filter(cast("ColumnElement[bool]", Participant.email == email))
        .first()
    )
    return participant_db


def get_participant_by_id_db(
    db: Session, participant_id: int
) -> type(Participant) | None:
    participant = (
        db.query(Participant)
        .filter(cast("ColumnElement[bool]", Participant.id == participant_id))
        .first()
    )
    return participant


def get_participants_by_owner_db(
    db: Session, offset: int, limit: int, owner_id: int
) -> list[type(Participant)] | None:
    participants_db = (
        db.query(Participant)
        .order_by(desc(cast("ColumnElement[int]", Participant.id)))
        .filter(cast("ColumnElement[bool]", Participant.creator_id == owner_id))
        .offset(offset)
        .limit(limit)
        .all()
    )
    return participants_db


def get_participant_by_name_db(
    db: Session, name: str, offset: int, limit: int, user_id: int
) -> list[type(Participant)] | None:
    names_parts = name.split()
    name_filters = []

    for part in names_parts:
        name_filters.append(
            or_(
                Participant.first_name.ilike(f"%{part}%"),
                Participant.second_name.ilike(f"%{part}%"),
                Participant.third_name.ilike(f"%{part}%")
            )
        )

    participants_db = (
        db.query(Participant)
        .filter(cast("ColumnElement[bool]", Participant.creator_id == user_id))
        .filter(*name_filters)
        .offset(offset)
        .limit(limit)
        .all()
    )
    return participants_db


def get_participant_stats_db(db: Session, participant_id: int, owner_id: int):
    participants_db = (
        db.query(Participant, Match)
        .join(TeamParticipant, TeamParticipant.participant_id == Participant.id)
        .outerjoin(Match, Match.winner_id == TeamParticipant.team_id)
        .filter(Participant.id == participant_id, Participant.creator_id == owner_id)
        .all()
    )

    response = {}
    if participants_db:
        participant = participants_db[0][0]
        response = {'participant': {participant}}
        response.update({
            'team_wins': [{
                "match_id": match.id,
                "team_id": match.winner_id,
                "team_score":
                    match.team1_score if match.winner_id == match.team1_id else match.team2_score,
            }
                for _, match in participants_db if match is not None
            ]
        })

    return response


def hide_participant_db(db: Session, participant_db: type(Participant)):
    participant_db.hidden = True
    db.add(participant_db)
    db.commit()


def update_participant_db(
    db: Session,
    participant_db: type(Participant),
    participant_data: ParticipantUpdateSchema,
):
    team_db = (
        db.query(Team)
        .filter(
            cast(
                "ColumnElement[bool]",
                Team.name == f"default_team_{participant_db.email}",
            )
        )
        .first()
    )
    team_db.name = (
        f"default_team_{participant_data.email}"
        if participant_data.email is not None
        else team_db.name
    )

    for var, value in vars(participant_data).items():
        (
            setattr(participant_db, var, value)
            if value is not None
            else getattr(participant_db, var)
        )
    db.add(participant_db)
    db.add(team_db)
    db.commit()
