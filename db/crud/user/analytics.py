"""Личная аналитика судьи.

Считается по существующим таблицам без миграций:
- nomination_event_judge — мероприятия/номинации, где пользователь судья;
- criteria_judge         — команды, оценки и участники по критериям;
- match.last_result_creator_id — матчи, результат которых ввёл судья
  (учитывается текущее состояние: поле перезаписывается при пересчёте);
- appeal_message         — ответы в апелляциях (по ФИО отправителя,
  т.к. sender_id в таблице не хранится).

Период (period): "all" | "year" | "month" — окна считаются от сегодняшнего
дня; для year/month дополнительно возвращается блок comparison с метриками
текущего и предыдущего периода (для сравнения по срокам).
"""

from datetime import date, datetime, timedelta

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


def _period_windows(period: str) -> tuple | None:
    """Окна (текущее, предыдущее) для period=year|month. None для 'all'."""
    if period not in ("year", "month"):
        return None

    today = datetime.utcnow().date()
    if period == "month":
        current_start = today.replace(day=1)
        previous_end = current_start - timedelta(days=1)
        previous_start = previous_end.replace(day=1)
    else:
        current_start = today.replace(month=1, day=1)
        previous_end = current_start - timedelta(days=1)
        previous_start = previous_end.replace(month=1, day=1)

    return (current_start, today), (previous_start, previous_end)


def _event_holding_date(event_data: dict) -> date | None:
    """Дата начала проведения мероприятия из строки ISO-формата."""
    raw = (event_data.get("holding_start_date") or "")[:10]
    try:
        return date.fromisoformat(raw)
    except ValueError:
        return None


def _aggregate_events(events: list[dict], start: date, end: date) -> dict:
    """Суммарные метрики по мероприятиям, попавшим в окно [start, end]."""
    subset = []
    for event_data in events:
        holding = _event_holding_date(event_data)
        if holding is not None and start <= holding <= end:
            subset.append(event_data)

    scores_count = 0
    weighted_avg = 0.0
    for event_data in subset:
        count = event_data.get("scores_count") or 0
        avg = event_data.get("avg_score")
        scores_count += count
        if avg is not None and count:
            weighted_avg += float(avg) * count

    return {
        "events_count": len(subset),
        "nominations_count": sum(e.get("nominations_count") or 0 for e in subset),
        "teams_judged": sum(e.get("teams_judged") or 0 for e in subset),
        "participants_count": sum(e.get("participants_count") or 0 for e in subset),
        "matches_count": sum(e.get("matches_count") or 0 for e in subset),
        "scores_count": scores_count,
        "avg_score": round(weighted_avg / scores_count, 2) if scores_count else None,
        "appeals_answered": 0,  # заполняется вызывающим кодом
    }


def _appeals_in_window(db: Session, user_db: User, start: date, end: date) -> int:
    """Отвеченные апелляции судьи за окно [start, end] (по created_at)."""
    full_name = (
        f"{user_db.second_name} {user_db.first_name} {user_db.third_name}".strip()
    )
    if not full_name:
        return 0

    return (
        db.query(func.count(func.distinct(AppealMessage.appeal_id)))
        .join(Appeal, Appeal.id == AppealMessage.appeal_id)
        .filter(
            AppealMessage.sender_role == "judge",
            AppealMessage.sender_name == full_name,
            AppealMessage.created_at >= datetime.combine(start, datetime.min.time()),
            AppealMessage.created_at
            < datetime.combine(end, datetime.min.time()) + timedelta(days=1),
        )
        .scalar()
        or 0
    )


def get_judge_analytics_db(db: Session, user_id: int, period: str = "all") -> dict:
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

    result = {
        "events_count": len(event_ids),
        "nominations_count": len(nomination_event_ids),
        "teams_judged": len(team_ids),
        "participants_count": participants_count,
        "matches_count": matches_count,
        "scores_count": scores_count or 0,
        "avg_score": round(float(avg_score), 2) if avg_score is not None else None,
        "appeals_answered": appeals_answered,
        "events": events,
        "period": period,
    }

    # --- сравнение по срокам: текущий и предыдущий период ---
    windows = _period_windows(period)
    if windows is not None:
        (cur_start, cur_end), (prev_start, prev_end) = windows

        current = _aggregate_events(events, cur_start, cur_end)
        current["appeals_answered"] = _appeals_in_window(
            db, user_db, cur_start, cur_end
        )

        previous = _aggregate_events(events, prev_start, prev_end)
        previous["appeals_answered"] = _appeals_in_window(
            db, user_db, prev_start, prev_end
        )

        result["comparison"] = {
            "current": current,
            "previous": previous,
            "current_label": cur_start.isoformat(),
            "previous_label": f"{prev_start.isoformat()} — {prev_end.isoformat()}",
        }

    return result
