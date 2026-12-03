import asyncio
import logging
import os
import json
from contextlib import asynccontextmanager
import time
import traceback
from fastapi import HTTPException
from fastapi import Response as fastapiResponse
from starlette import status
from starlette.staticfiles import StaticFiles
from starlette.responses import FileResponse

from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from telegram_bot.bot import send_message_to_telegram, send_file_to_telegram

from generated_code.generate_helper import generate_request
from utils.log_retention import log_retention_loop

from config import get_settings
from db import database
from routes.annotation.annotation import annotation
from routes.auth.auth import auth
from routes.auth.webauthn import webauthn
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
from routes.appeal.appeal import appeal
from routes.system_notice.system_notice import system_notice
from routes.organizer.organizer import organizers
from routes.certificate.certificate import certificate
from routes.event_registration.event_registration import event_registration
from routes.api_key.api_key import api_key
from routes.open_api.open_api import open_api
from routes.webhook.webhook import webhook
from routes.public_profile.public_profile import public_profiles


from db.models.annotations import Annotation
from db.models.bracket import Bracket
from db.models.bracket_team import BracketTeam
from db.models.criteria import Criteria
from db.models.criteria_team import CriteriaTeam
from db.models.equipment import Equipment
from db.models.certifiacte import Certificate
from db.models.organizer import Organizer
from db.models.event import Event
from db.models.group import Group
from db.models.group_team import GroupTeam
from db.models.match import Match
from db.models.nomination import Nomination
from db.models.nomination_event import NominationEvent
from db.models.certificate_organizers import CertificateOrganizer
from db.models.event_organizer import EventOrganizer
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
from db.models.requests import Request
from db.models.responses import Response
from db.database import SessionLocal

from db.models.reset_token import ResetToken
from db.models.email_verification_code import EmailVerificationCode
from db.models.appeal import Appeal, AppealMessage
from db.models.event_form_field import EventFormField
from db.models.event_registration import EventRegistration
# таблицы открытых API: ключи пользователей и их вебхуки (нужны до create_all)
from db.models.api_key import ApiKey
from db.models.webhook import Webhook
# импорт нужен до create_all — иначе таблица ключей WebAuthn не создастся
from db.models.webauthn_credential import WebauthnCredential
# публичные профили участников (aems.by/{slug}) — нужны до create_all
from db.models.public_profile import PublicProfile
# токен Яндекс Музыки блока профиля — до create_all
from db.models.yandex_music import YandexMusicToken
# одноразовый код передачи участника другому пользователю — до create_all
from db.models.participant_transfer import ParticipantTransferCode

settings = get_settings()

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    # журнал запросов (requests/responses) растёт с каждым запросом —
    # чистим старое раз в сутки, иначе диск заполнится неограниченно
    retention_task = asyncio.create_task(log_retention_loop())
    yield
    retention_task.cancel()


app = FastAPI(lifespan=lifespan)


@app.middleware("http")
async def client_ip_context_middleware(request, call_next):
    """Сохраняет IP клиента в контексте выполнения.

    Нужно для проверки адреса полного доступа администратора
    (201.58.181.127) в сервисах, куда Request не проброшен:
    см. utils.ip_access.set_current_client_ip / has_foreign_access.
    """
    from utils.ip_access import get_client_ip, set_current_client_ip

    set_current_client_ip(get_client_ip(request))
    try:
        return await call_next(request)
    finally:
        set_current_client_ip("")


database.Base.metadata.create_all(bind=database.engine)

origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "https://localhost:3000",
    "https://127.0.0.1:3000",
    "http://localhost:3001",
    "http://127.0.0.1:3001",
    "http://127.0.0.1:9000",
    "https://b-cloud.xyz",
    "https://www.b-cloud.xyz",
    "https://aems.by",
    "https://www.aems.by",
    "https://e.catalyst.b-cloud.xyz",
    # прод-домены только по https: http://-варианты убраны —
    # запрос с незашифрованного origin не должен проходить CORS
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
    return {"message": "hello world"}


# Ключи, значения которых никогда не пишем в логи/таблицу requests
SENSITIVE_FIELDS = {
    "password",
    "new_password",
    "new_password_retyped",
    "hashed_password",
    "code",
    "captcha_token",
    "token",
    "reset_token",
    "access_token",
    # персональный API-ключ и секрет подписи вебхука
    "api_key",
    "secret",
}


def _mask_sensitive_value(key: str, value):
    if key.lower() in SENSITIVE_FIELDS:
        return "***"
    if isinstance(value, dict):
        return {k: _mask_sensitive_value(k, v) for k, v in value.items()}
    if isinstance(value, list):
        return [_mask_sensitive_value(key, v) for v in value]
    return value


async def _mask_sensitive_body(request: Request) -> str:
    """Тело запроса с маскированными паролями/кодами/токенами."""
    raw = await request.body()
    if not raw:
        return ""
    content_type = request.headers.get("content-type", "")
    if "json" in content_type:
        try:
            data = json.loads(raw)
            return json.dumps(
                {k: _mask_sensitive_value(k, v) for k, v in data.items()},
                ensure_ascii=False,
            )
        except (ValueError, AttributeError):
            pass
    return "***" if any(s in content_type for s in ("form", "text")) else str(raw[:200])


def _mask_sensitive_params(params) -> dict:
    """Query-параметры без одноразовых кодов и токенов."""
    return {k: _mask_sensitive_value(k, v) for k, v in params.items()}


def _mask_sensitive_response(body: str) -> str:
    """Тело ответа без API-ключей, секретов вебхуков и кодов.

    Без этого персональный ключ оседал бы в таблице responses и в
    сгенерированных replay-скриптах (generated_code/).
    """
    try:
        data = json.loads(body)
    except (ValueError, TypeError):
        return body
    if not isinstance(data, dict):
        return body
    return json.dumps(
        {k: _mask_sensitive_value(k, v) for k, v in data.items()},
        ensure_ascii=False,
    )


@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    if "no_logging" in request.headers or settings.debug == "True":
        response = await call_next(request)
        return response

    # Не пишем в лог учётные данные: куки/заголовки авторизации маскируются,
    # иначе JWT всех пользователей оседают в таблицах requests/responses
    # и в сгенерированных replay-скриптах (generated_code/).
    sensitive_headers = {
        b"cookie",
        b"authorization",
        b"set-cookie",
        b"x-api-key",
    }
    masked_headers = [
        (key, b"***" if key.lower() in sensitive_headers else value)
        for key, value in request.headers.raw
    ]
    # Тела запросов тоже маскируем: без этого пароли, одноразовые
    # коды и токены оседают в таблице requests и в replay-скриптах
    masked_body = await _mask_sensitive_body(request)
    request_info = {
        "timestamp": str(time.time()),
        "url": str(request.url),
        "method": request.method,
        "headers": str(masked_headers),
        "query_params": str(_mask_sensitive_params(request.query_params)),
        "path_params": str(request.path_params),
        "body": masked_body,
    }

    traceback_: str = ""
    exception_message = ""
    response = None
    try:
        response = await call_next(request)
    except Exception as exc:
        exception_message = exc
        traceback_ = "".join(
            traceback.format_exception(type(exc), exc, exc.__traceback__)
        )

    response_body = ""
    status_code = ""
    try:
        if response is None:
            status_code = "500"
        else:
            status_code = str(response.status_code)
            iterator = getattr(response, "body_iterator", None)
            if iterator is not None:
                # в журнал пишем только первую порцию тела и тут же
                # возвращаем итератор на место: буферизовать целиком
                # большие выгрузки/файлы нельзя — съест память
                first_chunk = None
                async for chunk in iterator:
                    first_chunk = chunk
                    break
                if first_chunk is not None:
                    media_type = (response.media_type or "").lower()
                    if media_type.startswith(
                        ("image/", "audio/", "video/", "font/")
                    ) or media_type in (
                        "application/octet-stream",
                        "application/pdf",
                        "application/zip",
                    ):
                        # бинарные ответы (обложки, файлы) в журнал
                        # не пишем: NUL-байты не проходят в PostgreSQL,
                        # а мусор из картинок в логах не нужен
                        response_body = f"<binary: {media_type or 'unknown'}>"
                    else:
                        # текст: убираем NUL — PostgreSQL не принимает
                        # строковые литералы с \x00
                        response_body = _mask_sensitive_response(
                            first_chunk.decode(errors="replace").replace(
                                "\x00", ""
                            )
                        )

                    async def _rechain(first, rest):
                        yield first
                        async for item in rest:
                            yield item

                    response.body_iterator = _rechain(first_chunk, iterator)
    except Exception as exc:
        response_body = "no body (INTERNAL SERVER ERROR)"
        status_code = "500"
        if not exception_message:
            exception_message = exc
            traceback_ = "".join(
                traceback.format_exception(type(exc), exc, exc.__traceback__)
            )

    # Вся синхронная работа с БД (insert в requests/responses, replay-скрипт)
    # вынесена из event loop в отдельный поток: раньше на каждый запрос в цикле
    # делалось 3 коммита — это сериализовало запросы воркера и тормозило ответы
    # при большом числе одновременных пользователей.
    def _persist_log() -> tuple:
        with SessionLocal() as db:
            request_log: Request = Request(**request_info)
            db.add(request_log)
            db.flush()

            response_log: Response = Response(
                timestamp=str(time.time()),
                status=status_code,
                body=response_body,
                traceback=traceback_,
            )
            db.add(response_log)
            db.flush()

            request_log.response = response_log
            request_log.response_id = response_log.id

            # replay-скрипт — только при ошибке: файл на каждый запрос
            # съел бы диск и inode за считанные часы под нагрузкой
            if traceback_ or status_code == "500":
                try:
                    request_log.filename = generate_request(
                        request_log, exception_message
                    )
                except Exception:
                    logger.warning(
                        "не удалось сгенерировать replay-скрипт", exc_info=True
                    )
            db.add(request_log)
            db.commit()
            return (
                request_log.id,
                request_log.filename,
                request_log.url,
                request_log.method,
            )

    # сбой журнала не должен ронять запрос: сайт продолжает работать под
    # нагрузкой, даже если таблицы requests/responses временно недоступны
    try:
        request_id, request_filename, request_url, request_method = (
            await asyncio.to_thread(_persist_log)
        )
    except Exception:
        logger.warning("не удалось записать журнал запроса", exc_info=True)
        request_id, request_filename = 0, None
        request_url = request_info["url"]
        request_method = request_info["method"]

    if status_code == "500":
        title = "ВНИМАНИЕ ВСЕМ ТЕРПЕТЬ и ВЕРИТЬ\nАШЫБКА 500 АХТУНГ\n"
        request_id_str = f"request_id :: {str(request_id)}\n"
        url = f"url :: {str(request_url)}\n"
        method = f"method :: {str(request_method)}\n"

        if request_filename:
            try:
                with open(request_filename, "rb") as file:
                    await send_file_to_telegram(
                        file, f"{title}{request_id_str}{url}{method}"
                    )
            except Exception:
                logger.warning(
                    "не удалось отправить алерт о500 в телеграм",
                    exc_info=True,
                )

        if exception_message:
            # клиенту — честный500 (его отдаст Starlette), а не
            # заглушка200 с "error is logged"
            raise exception_message

        return fastapiResponse(
            content=json.dumps({"message": "error is logged"}),
            status_code=500,
        )

    return response


app.include_router(auth)
app.include_router(webauthn)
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
app.include_router(appeal)
app.include_router(system_notice)
app.include_router(organizers)
app.include_router(certificate)
app.include_router(event_registration)
app.include_router(api_key)
app.include_router(open_api)
app.include_router(webhook)
app.include_router(public_profiles)

app.mount(
    "/static/images", StaticFiles(directory="static/images"), name="static/images"
)
app.mount("/static/files", StaticFiles(directory="static/files"), name="static/files")


if __name__ == "__main__":
    # uvicorn.run(app, host="127.0.0.1", port=8000)
    asyncio.run(send_message_to_telegram("server has been launched"))
    os.system("alembic upgrade head")
    os.system("uvicorn main:app --host 0.0.0.0 --port 8000 --root-path /backend")
