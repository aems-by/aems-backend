from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.responses import Response

from db.crud.user.user import create_user_db
from db.schemas.user.edit_profile import EditProfileSchema
from db.schemas.user.edit_user import EditUserSchema
from db.schemas.user.register import UserRegisterSchema
from db.schemas.user.user_create import UserCreateSchema
from db.schemas.user.user_get import UserGetSchema
from db.schemas.user.user_role import UserRole
from dependencies.dependencies import get_db, authorized_only
from routes.user.users_service import UsersService
from urls import URLs

users = APIRouter(prefix=URLs.user_prefix.value, tags=URLs.user_tags.value)


@users.get(URLs.profile.value)
async def get_my_profile(
    response: Response,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
) -> UserGetSchema:
    service = UsersService(db)
    return await service.get_user_data(response, token)


@users.get(URLs.users.value)
async def list_users(
    response: Response,
    offset: Annotated[int, Query(gte=0)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 49,
    is_approved: bool = Query(default=True),
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = UsersService(db)
    return await service.list(response, token, offset, limit, is_approved)


@users.get(URLs.get_judges.value)
async def list_judges(
    response: Response,
    offset: Annotated[int, Query(gte=0)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 49,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = UsersService(db)
    return await service.get_judges(response, token, offset, limit)


@users.get(URLs.get_users_by_name.value)
async def get_users_by_name(
    response: Response,
    name: Annotated[str, Query()],
    offset: Annotated[int, Query(gte=0)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 49,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = UsersService(db)
    return await service.get_users_by_name(response, token, name, offset, limit)


@users.get(URLs.get_judges_full_names_by_name_part.value)
async def get_judges_full_names_by_name_part(
    response: Response,
    name: Annotated[str, Query()],
    offset: Annotated[int, Query(gte=0)] = 0,
    limit: Annotated[int, Query(lt=50, gt=0)] = 49,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db)
    ):
    service = UsersService(db)
    return await service.get_judges_full_names_by_name_part(response, token, name, offset, limit)


@users.patch(URLs.profile.value)
async def edit_profile(
    response: Response,
    user_data: EditProfileSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = UsersService(db)
    return await service.edit_profile(response, token, user_data)


@users.get(URLs.user_data.value)
async def get_user_by_id(
    response: Response,
    user_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
) -> UserGetSchema:
    service = UsersService(db)
    return await service.get_user_by_id(response, token, user_id)


@users.patch(URLs.user_data.value)
async def edit_user_by_id(
    response: Response,
    user_id: Annotated[int, Query()],
    user_data: EditUserSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = UsersService(db)
    return await service.edit_user_data(response, token, user_data, user_id)


@users.get(URLs.create_admin.value)
async def create_super_admin(db: AsyncSession = Depends(get_db)):
    user = UserCreateSchema(
        email="test@mail.ru",
        password="7689462",
        first_name="Akira",
        second_name="Akira",
        third_name="Akira",
        phone="+375(77)777-77-77",
        educational_institution=None,
        region="Akira",
        role=UserRole.admin,
    )
    create_user_db(db, user)
    return {"message": "admin created"}


@users.post(URLs.create_user.value)
async def create_user(
    response: Response,
    user: UserCreateSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = UsersService(db)
    return await service.create_user(response, user, token)


@users.post(URLs.register.value)
async def register(
    user: UserRegisterSchema,
    db: AsyncSession = Depends(get_db),
):
    service = UsersService(db)
    return await service.register(user)


@users.post(URLs.check_email.value)
async def check_email(
    email: str,
    db: AsyncSession = Depends(get_db),
):
    service = UsersService(db)
    return await service.check_email(email)


@users.patch(URLs.user_approve.value)
async def approve_user_by_id(
    response: Response,
    user_id: Annotated[int, Query()],
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = UsersService(db)
    return await service.approve_user_by_id(response, token, user_id)


@users.delete(URLs.delete_user_not_approved.value)
async def delete_user_not_approved(
    response: Response,
    user_id: int,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = UsersService(db)
    return await service.delete_user_not_approved(
        response, token, user_id
    )
