from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Request
from fastapi.params import Query
from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.user.user_login import UserLoginSchema
from dependencies.dependencies import get_db, authorized_only
from routes.auth.auth_service import AuthService
from urls import URLs
from utils.captcha import verify_turnstile
from utils.rate_limit import make_rate_limit


auth = APIRouter(prefix=URLs.auth_prefix.value, tags=URLs.auth_tags.value)

# Ограничение входа по IP-адресу (restrict_login_ip) отключено,
# вместо него — скользящее окно по IP (защита от перебора паролей)
login_rate_limit = Depends(make_rate_limit("login", limit=10, window_seconds=300))
code_rate_limit = Depends(make_rate_limit("email_code", limit=10, window_seconds=300))
resend_rate_limit = Depends(
    make_rate_limit("resend_code", limit=5, window_seconds=600)
)


@auth.get(URLs.authenticate.value)
async def authenticate(
    response: Response,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    service = AuthService(db)
    return service.authenticate(response, token)


@auth.post(URLs.login.value)
async def login(
    response: Response,
    user: UserLoginSchema,
    request: Request,
    db: Session = Depends(get_db),
    _rate_limit=login_rate_limit,
):
    # сначала капча, чтобы не перебирать пароли без прохождения проверки
    verify_turnstile(user.captcha_token, request, expected_action="login")
    service = AuthService(db)
    return service.login(response, user)


@auth.post(URLs.verify_email_code.value)
async def verify_email_code(
    response: Response,
    email: Annotated[str, Query()],
    code: Annotated[str, Query()],
    db: Session = Depends(get_db),
    _rate_limit=code_rate_limit,
) -> dict[str, str | bool]:
    service = AuthService(db)
    return service.verify_email_code(response, email, code)


@auth.post(URLs.resend_verification_code.value)
async def resend_verification_code(
    background_tasks: BackgroundTasks,
    email: Annotated[str, Query()],
    db: Session = Depends(get_db),
    _rate_limit=resend_rate_limit,
) -> dict[str, str]:
    service = AuthService(db)
    return service.resend_verification_code(email, background_tasks)


@auth.post(URLs.logout.value)
async def logout(
    response: Response,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    service = AuthService(db)
    return service.logout(response, token)


@auth.get(URLs.first_login.value)
async def login_by_token(
    response: Response,
    token: str,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    service = AuthService(db)
    return service.login_by_token(response, token)


@auth.post(URLs.reset_password.value)
async def reset_password(
    reset_token: Annotated[str, Query()],
    new_password: str,
    new_password_retyped: str,
    db: Session = Depends(get_db),
):
    service = AuthService(db)
    return service.reset_password(reset_token, new_password, new_password_retyped)
