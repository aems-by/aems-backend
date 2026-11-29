"""Открытые API по API-ключу (заголовок ``X-API-Key``).

Доступ по персональному ключу из настроек пользователя. Организатор
видит свои мероприятия и их данные, администратор — все мероприятия.
"""

import json

from fastapi import BackgroundTasks, HTTPException
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, Field
from sqlalchemy import desc, func
from sqlalchemy.orm import Session
from starlette import status

from db.crud.certificate.certificate import get_certificate_by_filter_db
from db.crud.criteria.criteria import get_nomination_event_criteria_results
from db.crud.event.event import (
    get_event_by_id_db,
    get_events_by_owner_or_ids_db,
    get_events_for_api_user_db,
)
from db.crud.event_registration.event_registration import (
    count_registrations_db,
    delete_registration_db,
    get_registration_by_id_db,
    get_registrations_by_event_db,
)
from db.crud.match.match import (
    get_group_results_db,
    get_playoff_results_db,
    get_swiss_results_db,
)
from db.crud.nomination_event.nomination_event import (
    get_nominations_events_teams_participants_db,
)
from db.crud.participant.participant import get_participant_stats_db
from db.crud.race_round.race_round import get_race_rounds_full_info_db
from db.models.certifiacte import Certificate
from db.models.event import Event
from db.models.event_registration import EventRegistration
from db.models.nomination_event import NominationEvent
from db.models.participant import Participant
from db.models.user import User
from db.schemas.event_registration.event_registration import (
    EventRegistrationCreateSchema,
)
from db.schemas.webhook.webhook import (
    WEBHOOK_EVENT_TYPES,
    WebhookCreateSchema,
    WebhookUpdateSchema,
)
from managers.webhook_manager import WebhookManager
from routes.event_registration.event_registration_service import (
    EventRegistrationService,
)

_VALID_STATUSES = {
    EventRegistration.STATUS_NEW,
    EventRegistration.STATUS_CONFIRMED,
    EventRegistration.STATUS_REJECTED,
}

_NOMINATION_TYPES = ("time", "criteria", "group", "olympic", "swiss")
_EVENT_LEVELS = ("republic", "regional", "district", "city", "other")

# результаты соревнований отдаём частями — защита от «тяжёлых» мероприятий
_STANDINGS_PAGE_LIMIT = 1000


class OpenRegistrationStatusSchema(BaseModel):
    """Новый статус заявки для PATCH /registrations/{id}/status."""

    status: str = Field(min_length=1, max_length=20)


class OpenApiService:
    def __init__(self, db: Session):
        self.__db = db

    # --- /me, /meta, /stats ---------------------------------------------

    def me(self, user_db: User) -> dict:
        name = " ".join(
            part
            for part in (
                user_db.first_name,
                user_db.second_name,
                user_db.third_name,
            )
            if part
        )
        return {
            "id": user_db.id,
            "email": user_db.email,
            "name": name,
            "role": user_db.role,
            "events": "/api/open/events",
            "webhook_events": list(WEBHOOK_EVENT_TYPES),
            "docs": "https://aems.by/api-docs",
        }

    def meta(self, user_db: User) -> dict:
        """Справочники открытого API: статусы, типы, события вебхуков."""
        return {
            "registration_statuses": sorted(_VALID_STATUSES),
            "webhook_events": list(WEBHOOK_EVENT_TYPES),
            "nomination_types": list(_NOMINATION_TYPES),
            "event_levels": list(_EVENT_LEVELS),
            "signature_header": "X-AEMS-Signature",
            "signature_algorithm": "HMAC-SHA256 (hex)",
            "docs": "https://aems.by/api-docs",
            "rate_limit": {"limit": 120, "window_seconds": 60},
        }

    def stats(self, user_db: User) -> dict:
        """Сводка по данным, доступным ключа."""
        events = self.__visible_events(user_db)

        registrations = sum(
            count_registrations_db(self.__db, event_db.id)
            for event_db in events
        )

        participant_query = self.__db.query(func.count(Participant.id))
        if user_db.role != "admin":
            participant_query = participant_query.filter(
                Participant.creator_id == user_db.id
            )

        return {
            "events": len(events),
            "events_published": sum(
                1 for event_db in events if event_db.published
            ),
            "registrations": registrations,
            "participants": participant_query.scalar() or 0,
            "webhooks": len(
                WebhookManager(self.__db).list_by_user(user_db.id)
            ),
        }

    # --- мероприятия -----------------------------------------------------

    def list_events(self, user_db: User) -> list[dict]:
        return [
            self.__serialize_event(event_db)
            for event_db in self.__visible_events(user_db)
        ]

    def get_event(self, user_db: User, event_id: int) -> dict:
        return self.__serialize_event(
            self.__get_visible_event(user_db, event_id)
        )

    # --- номинации, команды, участники мероприятия ------------------------

    def list_nominations(self, user_db: User, event_id: int) -> list[dict]:
        event_db = self.__get_visible_event(user_db, event_id)
        nomination_events = (
            self.__db.query(NominationEvent)
            .filter(NominationEvent.event_id == event_db.id)
            .all()
        )
        result = []
        for nomination_event_db in nomination_events:
            team_participants = nomination_event_db.team_participants
            result.append(
                {
                    "id": nomination_event_db.id,
                    "nomination": (
                        nomination_event_db.nomination.name
                        if nomination_event_db.nomination
                        else None
                    ),
                    "type": self.__enum_value(nomination_event_db.type),
                    "participant_count": len(
                        {_.participant_id for _ in team_participants}
                    ),
                    "team_count": len(
                        {_.team_id for _ in team_participants}
                    ),
                    "registration_finished": (
                        nomination_event_db.registration_finished
                    ),
                    "tournament_started": nomination_event_db.tournament_started,
                }
            )
        return result

    def list_event_teams(self, user_db: User, event_id: int) -> list[dict]:
        event_db = self.__get_visible_event(user_db, event_id)
        rows = get_nominations_events_teams_participants_db(
            self.__db, [event_db]
        )
        teams: dict[int, dict] = {}
        for row in rows:
            for team in row.teams:
                entry = teams.setdefault(
                    team.id,
                    {"id": team.id, "name": team.name,
                     "nominations": [], "participants": []},
                )
                if row.nomination_name not in entry["nominations"]:
                    entry["nominations"].append(row.nomination_name)
                known = {p["id"] for p in entry["participants"]}
                for participant in team.participants:
                    if participant.id not in known:
                        entry["participants"].append(
                            self.__serialize_participant(participant)
                        )
        return list(teams.values())

    def list_event_participants(
        self, user_db: User, event_id: int
    ) -> list[dict]:
        event_db = self.__get_visible_event(user_db, event_id)
        rows = get_nominations_events_teams_participants_db(
            self.__db, [event_db]
        )
        participants: dict[int, dict] = {}
        for row in rows:
            for team in row.teams:
                for participant in team.participants:
                    entry = participants.setdefault(
                        participant.id,
                        {**self.__serialize_participant(participant),
                         "nominations": [], "teams": []},
                    )
                    if row.nomination_name not in entry["nominations"]:
                        entry["nominations"].append(row.nomination_name)
                    if team.name not in entry["teams"]:
                        entry["teams"].append(team.name)
        return list(participants.values())

    def get_standings(self, user_db: User, event_id: int) -> dict:
        """Итоги по всем номинациям мероприятия (результаты туров)."""
        event_db = self.__get_visible_event(user_db, event_id)
        nomination_events = (
            self.__db.query(NominationEvent)
            .filter(NominationEvent.event_id == event_db.id)
            .all()
        )

        standings = []
        for nomination_event_db in nomination_events:
            results = self.__compute_standings(nomination_event_db)
            standings.append(
                {
                    "nomination": (
                        nomination_event_db.nomination.name
                        if nomination_event_db.nomination
                        else None
                    ),
                    "type": self.__enum_value(nomination_event_db.type),
                    "results": jsonable_encoder(results),
                }
            )
        return {"event_id": event_db.id, "standings": standings}

    # --- заявки ----------------------------------------------------------

    def list_registrations(
        self,
        user_db: User,
        event_id: int,
        reg_status: str | None,
    ) -> list[dict]:
        event_db = self.__get_visible_event(user_db, event_id)
        self.__validate_status(reg_status)
        registrations = get_registrations_by_event_db(
            self.__db, event_db.id, reg_status
        )
        return [
            self.__serialize_registration(registration_db)
            for registration_db in registrations
        ]

    def list_registrations_across_events(
        self,
        user_db: User,
        event_id: int | None,
        reg_status: str | None,
        email: str | None,
        offset: int,
        limit: int,
    ) -> list[dict]:
        """Заявки по всем видимым мероприятиям (или одному)."""
        if event_id is not None:
            event_ids = [self.__get_visible_event(user_db, event_id).id]
        else:
            event_ids = [event_db.id for event_db in
                         self.__visible_events(user_db)]
        if not event_ids:
            return []

        self.__validate_status(reg_status)

        query = self.__db.query(EventRegistration).filter(
            EventRegistration.event_id.in_(event_ids)
        )
        if reg_status:
            query = query.filter(EventRegistration.status == reg_status)
        if email:
            query = query.filter(
                EventRegistration.email.ilike(f"%{email}%")
            )
        registrations = (
            query.order_by(desc(EventRegistration.created_at))
            .offset(offset)
            .limit(min(limit, _STANDINGS_PAGE_LIMIT))
            .all()
        )
        return [
            self.__serialize_registration(registration_db)
            for registration_db in registrations
        ]

    def get_registration(
        self, user_db: User, registration_id: int
    ) -> dict:
        registration_db = self.__get_visible_registration(
            user_db, registration_id
        )
        return self.__serialize_registration(registration_db)

    async def create_registration(
        self,
        user_db: User,
        event_id: int,
        data: EventRegistrationCreateSchema,
        background_tasks: BackgroundTasks,
    ) -> dict:
        """Приём заявки по API-ключу (без капчи — ключ уже организатора)."""
        event_db = self.__get_visible_event(user_db, event_id)
        if event_db.event_type != "registration":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "event does not accept registrations"},
            )
        return await EventRegistrationService(self.__db).create_registration(
            event_db, data, background_tasks
        )

    async def set_registration_status(
        self,
        user_db: User,
        registration_id: int,
        reg_status: str,
        background_tasks: BackgroundTasks,
    ) -> dict:
        registration_db = self.__get_visible_registration(
            user_db, registration_id
        )
        event_db = self.__get_visible_event(user_db, registration_db.event_id)
        return await EventRegistrationService(self.__db).change_status(
            registration_db, event_db, reg_status, background_tasks
        )

    def delete_registration(
        self, user_db: User, registration_id: int
    ) -> dict:
        registration_db = self.__get_visible_registration(
            user_db, registration_id
        )
        delete_registration_db(self.__db, registration_db)
        return {"message": "registration deleted"}

    # --- участники -------------------------------------------------------

    def list_participants(
        self,
        user_db: User,
        email: str | None,
        offset: int,
        limit: int,
    ) -> list[dict]:
        query = self.__db.query(Participant)
        if user_db.role != "admin":
            query = query.filter(Participant.creator_id == user_db.id)
        if email:
            query = query.filter(Participant.email.ilike(f"%{email}%"))
        participants = (
            query.order_by(desc(Participant.id))
            .offset(offset)
            .limit(min(limit, _STANDINGS_PAGE_LIMIT))
            .all()
        )
        return [
            self.__serialize_participant(participant_db)
            for participant_db in participants
        ]

    def get_participant(
        self, user_db: User, participant_id: int
    ) -> dict:
        participant_db = self.__get_visible_participant(
            user_db, participant_id
        )
        data = get_participant_stats_db(self.__db, participant_db.id)
        if not data:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "participant not found"},
            )
        return data

    def list_participant_certificates(
        self, user_db: User, participant_id: int
    ) -> list[dict]:
        participant_db = self.__get_visible_participant(
            user_db, participant_id
        )
        certificates = get_certificate_by_filter_db(
            self.__db, participant_id=participant_db.id
        )
        return [
            self.__serialize_certificate(certificate_db)
            for certificate_db in certificates
        ]

    # --- сертификаты -----------------------------------------------------

    def list_certificates(
        self, user_db: User, event_name: str | None
    ) -> list[dict]:
        query = self.__db.query(Certificate)
        if user_db.role != "admin":
            # сертификаты привязаны к мероприятию свободным текстом —
            # отдаём только те, чьё название совпадает с видимыми событиями
            visible_names = {
                event_db.name.strip().lower()
                for event_db in self.__visible_events(user_db)
            }
            if not visible_names:
                return []
            query = query.filter(
                func.lower(Certificate.event_name).in_(visible_names)
            )
        if event_name:
            query = query.filter(
                Certificate.event_name.ilike(f"%{event_name}%")
            )
        certificates = (
            query.order_by(desc(Certificate.id))
            .limit(_STANDINGS_PAGE_LIMIT)
            .all()
        )
        return [
            self.__serialize_certificate(certificate_db)
            for certificate_db in certificates
        ]

    # --- вебхуки ---------------------------------------------------------

    def list_webhooks(self, user_db: User) -> list[dict]:
        return [
            self.__serialize_webhook(webhook_db)
            for webhook_db in WebhookManager(self.__db).list_by_user(
                user_db.id
            )
        ]

    def create_webhook(
        self, user_db: User, data: WebhookCreateSchema
    ) -> dict:
        webhook_db = WebhookManager(self.__db).create(
            user_db.id, data.url, data.events
        )
        return self.__serialize_webhook(webhook_db)

    def update_webhook(
        self, user_db: User, webhook_id: int, data: WebhookUpdateSchema
    ) -> dict:
        webhook_db = WebhookManager(self.__db).update(
            user_db.id, webhook_id, data.url, data.events, data.is_active
        )
        return self.__serialize_webhook(webhook_db)

    def rotate_webhook(self, user_db: User, webhook_id: int) -> dict:
        webhook_db = WebhookManager(self.__db).rotate_secret(
            user_db.id, webhook_id
        )
        return self.__serialize_webhook(webhook_db)

    def delete_webhook(self, user_db: User, webhook_id: int) -> None:
        WebhookManager(self.__db).delete(user_db.id, webhook_id)

    # --- служебное -------------------------------------------------------

    def __visible_events(self, user_db: User) -> list[Event]:
        if user_db.role == "admin":
            return get_events_for_api_user_db(self.__db)
        judged_event_ids = [
            nomination_event.event_id
            for nomination_event in user_db.judged_events
        ]
        return get_events_by_owner_or_ids_db(
            self.__db, user_db.id, judged_event_ids
        )

    def __get_visible_event(self, user_db: User, event_id: int) -> Event:
        event_db = get_event_by_id_db(self.__db, event_id)
        if not event_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "event not found"},
            )
        visible = (
            user_db.role == "admin"
            or event_db.owner_id == user_db.id
            or any(
                nomination_event.event_id == event_id
                for nomination_event in user_db.judged_events
            )
        )
        if not visible:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "event not found"},
            )
        return event_db

    def __get_visible_registration(
        self, user_db: User, registration_id: int
    ) -> EventRegistration:
        registration_db = get_registration_by_id_db(
            self.__db, registration_id
        )
        if not registration_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "registration not found"},
            )
        # проверка видимости мероприятия поднимет 404 при отсутствии доступа
        self.__get_visible_event(user_db, registration_db.event_id)
        return registration_db

    def __get_visible_participant(
        self, user_db: User, participant_id: int
    ) -> Participant:
        participant_db = self.__db.query(Participant).filter(
            Participant.id == participant_id
        ).first()
        if not participant_db or (
            user_db.role != "admin"
            and participant_db.creator_id != user_db.id
        ):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "participant not found"},
            )
        return participant_db

    @staticmethod
    def __validate_status(reg_status: str | None) -> None:
        if reg_status and reg_status not in _VALID_STATUSES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "invalid status"},
            )

    def __compute_standings(self, nomination_event_db: NominationEvent):
        """Результаты номинации по её типу (или пусто, если не сыграно)."""
        nom_type = self.__enum_value(nomination_event_db.type)
        try:
            if nom_type == "group":
                if not nomination_event_db.groups:
                    return []
                return get_group_results_db(self.__db, nomination_event_db)
            if nom_type == "swiss":
                if not nomination_event_db.groups:
                    return []
                return get_swiss_results_db(self.__db, nomination_event_db)
            if nom_type == "olympic":
                if not nomination_event_db.bracket:
                    return []
                return get_playoff_results_db(self.__db, nomination_event_db)
            if nom_type == "criteria":
                return get_nomination_event_criteria_results(
                    self.__db, nomination_event_db
                )
            if nom_type == "time":
                return get_race_rounds_full_info_db(
                    self.__db, nomination_event_db
                )
        except (
            HTTPException,
            IndexError,
            KeyError,
            AttributeError,
            TypeError,
            ValueError,
        ):
            # турнир ещё не разыгран — отдаём пустой результат,
            # а не 500 на странице документации
            return []
        return []

    def __serialize_event(self, event_db: Event) -> dict:
        return {
            "id": event_db.id,
            "name": event_db.name,
            "event_type": event_db.event_type,
            "event_level": event_db.event_level,
            "event_place": event_db.event_place,
            "description": event_db.description,
            "participation_needs": event_db.participation_needs,
            "participant_question_email": event_db.participant_question_email,
            "published": event_db.published,
            "registration_mode": event_db.registration_mode,
            "capacity_limit": event_db.capacity_limit,
            "registrations_count": count_registrations_db(
                self.__db, event_db.id
            ),
            "registration_start_date": event_db.registration_start_date,
            "registration_finish_date": event_db.registration_finish_date,
            "holding_start_date": event_db.holding_start_date,
            "holding_finish_date": event_db.holding_finish_date,
            "organizers": [
                organizer.name for organizer in event_db.organizers
            ],
            "url": f"https://aems.by/events/{event_db.id}",
        }

    @staticmethod
    def __serialize_registration(
        registration_db: EventRegistration,
    ) -> dict:
        try:
            answers = json.loads(registration_db.answers or "{}")
        except ValueError:
            answers = {}
        return {
            "id": registration_db.id,
            "event_id": registration_db.event_id,
            "full_name": registration_db.full_name,
            "email": registration_db.email,
            "status": registration_db.status,
            "answers": answers,
            "created_at": registration_db.created_at.isoformat()
            if registration_db.created_at
            else None,
            "updated_at": registration_db.updated_at.isoformat()
            if registration_db.updated_at
            else None,
        }

    @staticmethod
    def __serialize_participant(participant_db) -> dict:
        return {
            "id": participant_db.id,
            "email": participant_db.email,
            "first_name": participant_db.first_name,
            "second_name": participant_db.second_name,
            "third_name": participant_db.third_name,
            "region": participant_db.region,
            "birth_date": participant_db.birth_date,
            "is_verified": participant_db.is_verified,
        }

    @staticmethod
    def __serialize_certificate(certificate_db: Certificate) -> dict:
        return {
            "id": certificate_db.id,
            "event_name": certificate_db.event_name,
            "nomination_name": certificate_db.nomination_name,
            "event_start_date": str(certificate_db.event_start_date),
            "event_end_date": str(certificate_db.event_end_date)
            if certificate_db.event_end_date
            else None,
            "participant_id": certificate_db.participant_id,
            "participant_educational_institution": (
                certificate_db.participant_educational_institution
            ),
            "organizers": [
                organizer.name for organizer in certificate_db.organizers
            ],
        }

    @staticmethod
    def __serialize_webhook(webhook_db) -> dict:
        try:
            events = json.loads(webhook_db.events or "[]")
        except ValueError:
            events = []
        return {
            "id": webhook_db.id,
            "url": webhook_db.url,
            "events": events,
            "is_active": webhook_db.is_active,
            "secret": webhook_db.secret,
            "created_at": webhook_db.created_at.isoformat()
            if webhook_db.created_at
            else None,
            "last_status": webhook_db.last_status,
            "last_delivered_at": webhook_db.last_delivered_at.isoformat()
            if webhook_db.last_delivered_at
            else None,
            "last_error": webhook_db.last_error,
        }

    @staticmethod
    def __enum_value(value) -> str:
        """Значение str-enum как строка (для JSON-ответов)."""
        return getattr(value, "value", value)
