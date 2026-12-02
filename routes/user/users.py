from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request
from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.user.edit_profile import EditProfileSchema
from db.schemas.user.edit_user import EditUserSchema
from db.schemas.user.register import UserRegisterSchema
from db.schemas.user.user_block import UserBlockSchema, UserUnblockSchema
from db.schemas.user.user_role_change import UserRoleChangeSchema
from db.schemas.user.user_create import UserCreateSchema
from db.schemas.user.user_get import UserGetSchema
from dependencies.dependencies import get_db, authorized_only
from routes.user.users_service import UsersService
from urls import URLs
from utils.captcha import verify_turnstile
from utils.ip_access import get_client_ip, is_admin_full_access_ip
from utils.rate_limit import make_rate_limit

users = APIRouter(prefix=URLs.user_prefix.value, tags=URLs.user_tags.value)

register_rate_limit = Depends(
    make_rate_limit("register", limit=5, window_seconds=3600)
)
check_email_rate_limit = Depends(
    make_rate_limit("check_email", limit=30, window_seconds=300)
)
# перебор пароля/ключа при повторной аутентификации блокировки
block_reauth_rate_limit = Depends(
    make_rate_limit("user_block_reauth", limit=10, window_seconds=300)
)


@users.get(URLs.profile.value)
async def get_my_profile(
    response: Response,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> UserGetSchema:
    service = UsersService(db)
    return service.get_user_data(response, token)


@users.get(URLs.my_analytics.value)
async def get_my_analytics(
    response: Response,
    period: str = "all",
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> dict:
    """Личная аналитика судьи (видит только свои метрики).

    period: all | year | month — окна для блока сравнения по срокам.
    """
    if period not in ("all", "year", "month"):
        period = "all"
    service = UsersService(db)
    return service.get_my_analytics(response, token, period)


@users.get(URLs.users.value)
async def list_users(
    response: Response,
    offset: Annotated[int, Query(gte=0)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 49,
    is_approved: bool = Query(default=True),
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = UsersService(db)
    return service.list(response, token, offset, limit, is_approved)


@users.get(URLs.get_judges.value)
async def list_judges(
    response: Response,
    offset: Annotated[int, Query(gte=0)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 49,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = UsersService(db)
    return service.get_judges(response, token, offset, limit)


@users.get(URLs.get_users_by_name.value)
async def get_users_by_name(
    response: Response,
    name: Annotated[str, Query()],
    offset: Annotated[int, Query(gte=0)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 49,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = UsersService(db)
    return service.get_users_by_name(response, token, name, offset, limit)


@users.get(URLs.get_judges_full_names_by_name_part.value)
async def get_judges_full_names_by_name_part(
    response: Response,
    name: Annotated[str, Query()],
    offset: Annotated[int, Query(gte=0)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 49,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db)
    ):
    service = UsersService(db)
    return service.get_judges_full_names_by_name_part(response, token, name, offset, limit)


@users.get(URLs.my_ip.value)
def get_my_ip(
    request: Request,
    token: str = Depends(authorized_only),
):
    """IP текущего запроса и признак адреса полного доступа.

    Показывается пользователю в скрытом меню настроек:
    для адреса полного доступа фронт отображает «localhost».
    """
    return {
        "ip": get_client_ip(request),
        "is_full_access": is_admin_full_access_ip(request),
    }


@users.patch(URLs.profile.value)
async def edit_profile(
    response: Response,
    user_data: EditProfileSchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = UsersService(db)
    return service.edit_profile(response, token, user_data)


@users.get(URLs.user_data.value)
async def get_user_by_id(
    response: Response,
    user_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> UserGetSchema:
    service = UsersService(db)
    return service.get_user_by_id(response, token, user_id)


@users.patch(URLs.user_data.value)
async def edit_user_by_id(
    response: Response,
    user_id: Annotated[int, Query()],
    user_data: EditUserSchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = UsersService(db)
    return service.edit_user_data(response, token, user_data, user_id)


@users.post(URLs.create_user.value)
async def create_user(
    response: Response,
    user: UserCreateSchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = UsersService(db)
    return service.create_user(response, user, token)


@users.post(URLs.register.value)
async def register(
    background_tasks: BackgroundTasks,
    user: UserRegisterSchema,
    request: Request,
    db: Session = Depends(get_db),
    _rate_limit=register_rate_limit,
):
    verify_turnstile(user.captcha_token, request, expected_action="register")
    service = UsersService(db)
    return service.register(user, background_tasks)


@users.post(URLs.check_email.value)
async def check_email(
    email: str,
    db: Session = Depends(get_db),
    _rate_limit=check_email_rate_limit,
):
    service = UsersService(db)
    return service.check_email(email)

    

@users.patch(URLs.user_approve.value)
async def approve_user_by_id(
    response: Response,
    background_tasks: BackgroundTasks,
    user_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = UsersService(db)
    return service.approve_user_by_id(response, token, user_id, background_tasks)


@users.delete(URLs.delete_user_not_approved.value)
async def delete_user_not_approved(
    response: Response,
    user_id: int,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    service = UsersService(db)
    return service.delete_user_not_approved(
        response, token, user_id
    )


@users.post(URLs.block_user.value)
async def block_user(
    response: Response,
    data: UserBlockSchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
    _rate_limit=block_reauth_rate_limit,
):
    """Блокировка пользователя: причина + повторная аутентификация админа."""
    service = UsersService(db)
    return service.block_user(response, token, data)


@users.post(URLs.unblock_user.value)
async def unblock_user(
    response: Response,
    data: UserUnblockSchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
    _rate_limit=block_reauth_rate_limit,
):
    service = UsersService(db)
    return service.unblock_user(response, token, data)


@users.post(URLs.change_user_role.value)
async def change_user_role(
    response: Response,
    data: UserRoleChangeSchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    """Смена ранга (роли) пользователя: admin / judge / specialist.

    Только для администратора; подтверждение выполняется на клиенте.
    """
    service = UsersService(db)
    return service.change_user_role(response, token, data)
