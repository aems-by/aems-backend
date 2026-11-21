"""Личная аналитика судьи.

Считается по существующим таблицам без миграций:
- nomination_event_judge — мероприятия/номинации, где пользователь судья;
- criteria_judge         — команды, оценки и участники по критериям;
- match.last_result_creator_id — матчи, результат которых ввёл судья
  (учитывается текущее состояние: поле перезаписывается при пересчёте);
- appeal_message         — ответы в апелляциях (по ФИО отправителя,
  т.к. sender_id в таблице не хранится).
"""

from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from db.models.appeal import Appeal, AppealMessage
from db.models.bracket import Bracket
from db.models.criteria import Criteria
from db.models.criteria_judge import CriteriaJudge
from db.models.event import Event
from db.models.group import Group
from db.models.match import Match
from db.models.nomination_event import NominationEvent
from db.models.nominatuin_event_judge import NominationEventJudge
from db.models.team import Team
from db.models.team_participant import TeamParticipant
from db.models.user import User


def get_judge_analytics_db(db: Session, user_id: int) -> dict:
    user_db = db.query(User).filter(User.id == user_id).first()
    if not user_db:
        return {}

    # --- номинации и мероприятия, где пользователь назначен судьёй ---
    nomination_events = (
        db.query(NominationEvent)
        .join(
            NominationEventJudge,
            NominationEventJudge.nomination_event_id == NominationEvent.id,
        )
        .filter(NominationEventJudge.judge_id == user_id)
        .all()
    )
    nomination_event_ids = [ne.id for ne in nomination_events]
    event_ids = sorted({ne.event_id for ne in nomination_events})

    # --- команды, по которым судья выставлял оценки ---
    team_ids = [
        row[0]
        for row in db.query(CriteriaJudge.team_id)
        .filter(CriteriaJudge.judge_id == user_id)
        .distinct()
        .all()
    ]

    # --- участники в оценённых судьёй командах ---
    participants_count = 0
    if team_ids:
        participants_count = (
            db.query(func.count(func.distinct(TeamParticipant.participant_id)))
            .filter(TeamParticipant.team_id.in_(team_ids))
            .scalar()
            or 0
        )

    # --- матчи, результат которых вводил судья ---
    matches_count = (
        db.query(func.count(Match.id))
        .filter(Match.last_result_creator_id == user_id)
        .scalar()
        or 0
    )

    # --- оценки ---
    scores_count, avg_score = (
        db.query(
            func.count(CriteriaJudge.id),
            func.avg(CriteriaJudge.score),
        )
        .filter(
            CriteriaJudge.judge_id == user_id,
            CriteriaJudge.score.isnot(None),
        )
        .one()
    )

    # --- апелляции, где судья отвечал (по ФИО отправителя) ---
    full_name = (
        f"{user_db.second_name} {user_db.first_name} {user_db.third_name}".strip()
    )
    appeals_answered = 0
    if full_name:
        appeals_answered = (
            db.query(func.count(func.distinct(AppealMessage.appeal_id)))
            .join(Appeal, Appeal.id == AppealMessage.appeal_id)
            .filter(
                AppealMessage.sender_role == "judge",
                AppealMessage.sender_name == full_name,
            )
            .scalar()
            or 0
        )

    # --- детализация по мероприятиям ---
    events = []
    if event_ids:
        events_db = db.query(Event).filter(Event.id.in_(event_ids)).all()

        nominations_per_event: dict[int, int] = {}
        for ne in nomination_events:
            nominations_per_event[ne.event_id] = (
                nominations_per_event.get(ne.event_id, 0) + 1
            )

        # команды/оценки судьи по мероприятиям
        # (criteria_judge -> criteria -> nomination_event -> event)
        scored_rows = (
            db.query(
                NominationEvent.event_id,
                func.count(func.distinct(CriteriaJudge.team_id)),
                func.count(CriteriaJudge.id),
                func.avg(CriteriaJudge.score),
            )
            .select_from(CriteriaJudge)
            .join(Criteria, Criteria.id == CriteriaJudge.criteria_id)
            .join(
                NominationEvent,
                NominationEvent.id == Criteria.nomination_event_id,
            )
            .filter(CriteriaJudge.judge_id == user_id)
            .group_by(NominationEvent.event_id)
            .all()
        )
        scored_per_event = {row[0]: row for row in scored_rows}

        # участники в командах, которые судья оценивал, по мероприятиям
        participants_rows = (
            db.query(
                NominationEvent.event_id,
                func.count(func.distinct(TeamParticipant.participant_id)),
            )
            .select_from(TeamParticipant)
            .join(Team, Team.id == TeamParticipant.team_id)
            .join(
                CriteriaJudge,
                CriteriaJudge.team_id == Team.id,
                isouter=True,
            )
            .join(
                Criteria,
                Criteria.id == CriteriaJudge.criteria_id,
                isouter=True,
            )
            .join(
                NominationEvent,
                NominationEvent.id == Criteria.nomination_event_id,
                isouter=True,
            )
            .filter(
                CriteriaJudge.judge_id == user_id,
                NominationEvent.event_id.isnot(None),
            )
            .group_by(NominationEvent.event_id)
            .all()
        )
        participants_per_event = {row[0]: row[1] for row in participants_rows}

        # матчи, введённые судьёй, по мероприятиям
        # (match -> group/bracket -> nomination_event -> event)
        matches_rows = (
            db.query(
                NominationEvent.event_id,
                func.count(func.distinct(Match.id)),
            )
            .select_from(Match)
            .join(
                Group,
                Group.id == Match.group_id,
                isouter=True,
            )
            .join(
                Bracket,
                Bracket.id == Match.bracket_id,
                isouter=True,
            )
            .join(
                NominationEvent,
                or_(
                    NominationEvent.id == Group.nomination_event_id,
                    NominationEvent.id == Bracket.nomination_event_id,
                ),
                isouter=True,
            )
            .filter(
                Match.last_result_creator_id == user_id,
                NominationEvent.event_id.isnot(None),
            )
            .group_by(NominationEvent.event_id)
            .all()
        )
        matches_per_event = {row[0]: row[1] for row in matches_rows}

        for event_db in events_db:
            row = scored_per_event.get(event_db.id)
            events.append(
                {
                    "id": event_db.id,
                    "name": event_db.name,
                    "holding_start_date": event_db.holding_start_date,
                    "holding_finish_date": event_db.holding_finish_date,
                    "nominations_count": nominations_per_event.get(event_db.id, 0),
                    "teams_judged": row[1] if row else 0,
                    "participants_count": participants_per_event.get(event_db.id, 0),
                    "matches_count": matches_per_event.get(event_db.id, 0),
                    "scores_count": row[2] if row else 0,
                    "avg_score": round(float(row[3]), 2) if row and row[3] else None,
                }
            )

    return {
        "events_count": len(event_ids),
        "nominations_count": len(nomination_event_ids),
        "teams_judged": len(team_ids),
        "participants_count": participants_count,
        "matches_count": matches_count,
        "scores_count": scores_count or 0,
        "avg_score": round(float(avg_score), 2) if avg_score is not None else None,
        "appeals_answered": appeals_answered,
        "events": events,
    }
