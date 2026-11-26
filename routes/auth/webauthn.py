from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.webauthn.webauthn import (
    WebauthnCredentialDeleteSchema,
    WebauthnLoginOptionsSchema,
    WebauthnLoginVerifySchema,
    WebauthnRegisterOptionsSchema,
    WebauthnRegisterVerifySchema,
)
from dependencies.dependencies import authorized_only, get_db
from managers.token import TokenManager
from routes.auth.webauthn_service import WebauthnService
from urls import URLs
from utils.rate_limit import make_rate_limit


webauthn = APIRouter(prefix=URLs.auth_prefix.value, tags=URLs.auth_tags.value)

# перебор email при входе по ключу — тот же лимит, что и на пароль
login_options_rate_limit = Depends(
    make_rate_limit("webauthn_login", limit=10, window_seconds=300)
)
login_verify_rate_limit = Depends(
    make_rate_limit("webauthn_login_verify", limit=10, window_seconds=300)
)
# привязка ключа — только после подтверждённого входа, но тоже лимитируем
register_rate_limit = Depends(
    make_rate_limit("webauthn_register", limit=30, window_seconds=300)
)


def _current_user_id(db: Session, response: Response, token: str) -> int:
    decoded = TokenManager(db).decode_token(token, response)
    return decoded.user_id


@webauthn.post(URLs.webauthn_register_options.value)
async def webauthn_register_options(
    response: Response,
    body: WebauthnRegisterOptionsSchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
    _rate_limit=register_rate_limit,
) -> dict:
    user_id = _current_user_id(db, response, token)
    return WebauthnService(db).register_options(user_id)


@webauthn.post(URLs.webauthn_register_verify.value)
async def webauthn_register_verify(
    response: Response,
    body: WebauthnRegisterVerifySchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
    _rate_limit=register_rate_limit,
) -> dict:
    user_id = _current_user_id(db, response, token)
    return WebauthnService(db).register_verify(user_id, body.response, body.name)


@webauthn.get(URLs.webauthn_credentials.value)
async def webauthn_credentials(
    response: Response,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> dict:
    user_id = _current_user_id(db, response, token)
    return {"credentials": WebauthnService(db).list_credentials(user_id)}


@webauthn.post(URLs.webauthn_credential_delete.value)
async def webauthn_credential_delete(
    response: Response,
    body: WebauthnCredentialDeleteSchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> dict:
    user_id = _current_user_id(db, response, token)
    return WebauthnService(db).delete_credential(user_id, body.credential_id)


@webauthn.post(URLs.webauthn_login_options.value)
async def webauthn_login_options(
    body: WebauthnLoginOptionsSchema,
    db: Session = Depends(get_db),
    _rate_limit=login_options_rate_limit,
) -> dict:
    return WebauthnService(db).login_options(body.email)


@webauthn.post(URLs.webauthn_login_verify.value)
async def webauthn_login_verify(
    response: Response,
    body: WebauthnLoginVerifySchema,
    request: Request,
    db: Session = Depends(get_db),
    _rate_limit=login_verify_rate_limit,
) -> dict:
    return WebauthnService(db).login_verify(
        response, body.email, body.response
    )
