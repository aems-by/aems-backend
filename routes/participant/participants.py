from typing import Annotated, Optional

from fastapi import APIRouter, Depends, Query, Request, UploadFile, BackgroundTasks, File, Form
from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.participant.participant_create import ParticipantCreateSchema
from db.schemas.participant.participant_get import ParticipantGetSchema
from db.schemas.participant.participant_update import ParticipantUpdateSchema
from db.schemas.participant.participant_transfer import (
    ParticipantTransferCheckSchema,
    ParticipantTransferConfirmSchema,
    ParticipantTransferVerifySchema,
)
from dependencies.dependencies import get_db, authorized_only, optional_token
from routes.participant.participants_service import ParticipantsService
from urls import URLs
from utils.rate_limit import make_rate_limit

participants = APIRouter(
    prefix=URLs.participant_prefix.value, tags=URLs.participant_tags.value
)


@participants.get(URLs.participant.value)
def get_my_participants(
    response: Response,
    request: Request,
    offset: Annotated[int, Query(gte=0, lt=50)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 10,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> list[ParticipantGetSchema]:
    service = ParticipantsService(db)
    return service.list_by_owner(response, token, offset, limit, request)


@participants.get(URLs.get_participant_stats.value)
def get_participant_stats(
    response: Response,
    participant_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = ParticipantsService(db)
    return service.get_participant_stats(response, token, participant_id)


# Публичная карточка участника (без авторизации; email — только для своих).
@participants.get(URLs.get_public_participant_card.value)
def get_public_participant_card(
    participant_id: Annotated[int, Query()],
    token: Annotated[str | None, Depends(optional_token)] = None,
    db: Session = Depends(get_db),
):
    service = ParticipantsService(db)
    return service.get_public_card(token, participant_id)


@participants.get(URLs.get_participant_by_name.value)
def get_participant_by_name(
    response: Response,
    request: Request,
    name: Annotated[str, Query()],
    offset: Annotated[int, Query(gte=0, lt=50)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 10,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = ParticipantsService(db)
    return service.get_participant_by_name(
        response, token, name, offset, limit, request
    )


@participants.get(URLs.get_participants_in_system.value)
def get_participants_in_system(
    response: Response,
    name: Annotated[str, Query()],
    offset: Annotated[int, Query(gte=0, lt=50)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 49,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = ParticipantsService(db)
    return service.get_participants_in_system(
        response, token, name, offset, limit
    )


@participants.get(URLs.get_participants_in_team.value)
def get_participants_in_team(
    response: Response,
    team_id: Annotated[int, Query()],
    name: Annotated[str, Query()] = None,
    offset: Annotated[int, Query(gte=0, lt=50)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 49,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = ParticipantsService(db)
    return service.get_participants_in_team(response, token, team_id, name, offset, limit)


@participants.post(URLs.participant.value)
async def create_participant(
    response: Response,
    background_tasks: BackgroundTasks,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
    photo: UploadFile = File(None),
    participant: str = Form(...),
) -> dict[str, str]:
    service = ParticipantsService(db)
    return await service.create(response, token, participant, photo, background_tasks)


@participants.post(URLs.create_excel_participants.value)
def create_excel_participants(
    response: Response,
    background_tasks: BackgroundTasks,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
    participants_file: UploadFile = File(),
) -> dict[str, str]:
    service = ParticipantsService(db)
    return service.create_by_excel(response, token, participants_file, background_tasks)


@participants.patch(URLs.participant.value)
async def update_participant(
    response: Response,
    request: Request,
    background_tasks: BackgroundTasks,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
    photo: UploadFile = File(None),
    participant_data: str = Form(...),
):
    service = ParticipantsService(db)
    return await service.update(
        response, token, participant_data, photo, background_tasks, request
    )


@participants.post(URLs.email_verification.value)
def email_verification(
    verification_token: Annotated[str, Query()],
    db: Session = Depends(get_db),
):
    service = ParticipantsService(db)
    return service.email_verification(verification_token)

@participants.get(URLs.get_is_verified.value)
def get_is_verified(
    participant_id: int,
    response: Response,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = ParticipantsService(db)
    return service.get_is_verified(response, token, participant_id)

@participants.post(URLs.check_email.value)
def check_email(
    email: str,
    db: Session = Depends(get_db),
):
    service = ParticipantsService(db)
    return service.check_email(email)


# --- передача участника другому пользователю ------------------------------
# шаг 1: проверка получателя + одноразовый код на почту отправителя
transfer_code_rate_limit = Depends(
    make_rate_limit("transfer_code", limit=5, window_seconds=300)
)
transfer_verify_rate_limit = Depends(
    make_rate_limit("transfer_verify", limit=10, window_seconds=300)
)


@participants.post(URLs.transfer_check.value)
def transfer_check(
    body: ParticipantTransferCheckSchema,
    request: Request,
    background_tasks: BackgroundTasks,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
    _rate_limit=transfer_code_rate_limit,
):
    service = ParticipantsService(db)
    return service.transfer_check(
        Response(),
        token,
        body.participant_id,
        body.recipient_email,
        background_tasks,
        request,
    )


@participants.post(URLs.transfer_verify.value)
def transfer_verify(
    body: ParticipantTransferVerifySchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
    _rate_limit=transfer_verify_rate_limit,
):
    service = ParticipantsService(db)
    return service.transfer_verify(
        Response(), token, body.participant_id, body.code
    )


@participants.post(URLs.transfer_confirm.value)
def transfer_confirm(
    body: ParticipantTransferConfirmSchema,
    background_tasks: BackgroundTasks,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = ParticipantsService(db)
    return service.transfer_confirm(
        Response(), token, body.participant_id, background_tasks
    )