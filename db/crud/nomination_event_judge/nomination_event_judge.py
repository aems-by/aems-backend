from typing import cast

from sqlalchemy import and_
from sqlalchemy.ext.asyncio import AsyncSession

from db.models.event import Event
from db.models.nomination import Nomination
from db.models.nomination_event import NominationEvent
from db.models.user import User
from db.schemas.nomination_event_judge.get_nomination_event_judge import (
    GetNominationEventJudgeSchema,
)
from db.schemas.nomination_event_judge.nomination_event_judge_data import (
    NominationEventJudgeDataSchema,
)


async def create_nomination_event_judge_db(
    db: AsyncSession,
    nomination_event_db: type(NominationEvent),
    judge_db: type(User),
):
    nomination_event_db.judges.append(judge_db)
    db.add(nomination_event_db)
    await db.commit()
    await db.refresh(nomination_event_db)


async def get_nomination_event_judge_db(
    nomination_event_db: type(NominationEvent),
):
    return nomination_event_db.judges


async def delete_nomination_event_judge_db(
    db: AsyncSession,
    nomination_event_db: type(NominationEvent),
    judge_db: type(User),
):
    nomination_event_db.judges.remove(judge_db)
    db.add(nomination_event_db)
    await db.commit()


def user_in_judge_team_db(nomination_event_db: NominationEvent, user_db: User):
    return user_db in nomination_event_db.judges
