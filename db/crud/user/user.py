from typing import cast

from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import ColumnElement, and_, desc, or_, select, update

from db.models.user import User
from db.schemas.user.edit_profile import EditProfileSchema
from db.schemas.user.edit_user import EditUserSchema
from db.schemas.user.register import UserRegisterSchema
from db.schemas.user.user_create import UserCreateSchema
from db.schemas.user.user_role import UserRole

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


async def create_user_db(db: AsyncSession, user: UserCreateSchema | UserRegisterSchema) -> type(User):
    hashed_password = pwd_context.hash(user.password)
    user_db = User(
        email=user.email,
        hashed_password=hashed_password,
        first_name=user.first_name,
        second_name=user.second_name,
        third_name=user.third_name,
        phone=user.phone,
        educational_institution=user.educational_institution,
        role=user.role,
        is_approved=user.is_approved if hasattr(user, "is_approved") else False,
    )
    db.add(user_db)
    await db.commit()
    await db.refresh(user_db)
    return user_db


async def get_users_db(db: AsyncSession, offset: int, limit: int, is_approved: bool):
    result = (select(User)
        .filter(cast("ColumnElement[bool]", User.is_approved == is_approved))
        .order_by(desc(cast("ColumnElement[int]", User.id)))
        .offset(offset)
        .limit(limit))
    user = await db.execute(result)
    users_db = user.scalars().all()
    return users_db

async def get_emails_db(db: AsyncSession):
    emails = await db.execute(select(User.email))
    return emails.scalars().all()


async def get_judges_db(db: AsyncSession, offset: int, limit: int):
    result = (select(User)
        .order_by(desc(cast("ColumnElement[int]", User.id)))
        .filter(
            and_(
                User.role == UserRole.judge,
                User.is_approved,
            )
        )
        .offset(offset)
        .limit(limit)
    )
    judges = await db.execute(result)
    judges_db = judges.scalars().all()
    return judges_db


async def get_users_by_name_db(
    db: AsyncSession, name: str, offset: int, limit: int
) -> list[type(User)] | None:
    names_parts = name.split()
    name_filters = []

    for part in names_parts:
        name_filters.append(
            or_(
                User.first_name.ilike(f"%{part}%"),
                User.second_name.ilike(f"%{part}%"),
                User.third_name.ilike(f"%{part}%"),
            )
        )

    result = (select(User)
        .filter(
            and_(
                User.is_approved,
                *name_filters
            )
        )
        .offset(offset)
        .limit(limit)
        )
    users = await db.execute(result)
    users_db = users.scalars().all()
    return users_db


async def get_judges_by_ids_db(db: AsyncSession, judges_ids: list[int]):
    judges_db = (await 
        db.execute(select(User)
        .filter(
            and_(
                cast("ColumnElement[bool]", User.role == UserRole.judge),
                User.is_approved,
                User.id.in_(judges_ids),
                )
            )
        )
    )
    return judges_db.scalars().all()


async def get_user_by_email_db(db: AsyncSession, email: str) -> type(User) | None:
    user_db = await db.execute(
        select(User).filter(cast("ColumnElement[bool]", User.email == email))
    )
    return user_db.scalars().first()


async def get_user_by_id_db(db: AsyncSession, user_id: int) -> type(User) | None:
    result = await db.execute(
        select(User).filter(cast("ColumnElement[bool]", User.id == user_id))
    )
    user_db = result.scalar_one_or_none()

    if user_db:
        await db.refresh(user_db)
        return user_db


async def edit_profile_db(
    db: AsyncSession, user_data: EditProfileSchema, user_id: int, update_user_password: bool
):
    result = await db.execute(select(User).filter(cast("ColumnElement[bool]", User.id == user_id)))
    user_db = result.scalars().first()

    if update_user_password:
        user_db.hashed_password = pwd_context.hash(user_data.new_password)
    user_db.first_name = (
        user_data.first_name if user_data.first_name else user_db.first_name
    )
    user_db.second_name = (
        user_data.second_name if user_data.second_name else user_db.second_name
    )
    user_db.third_name = (
        user_data.third_name if user_data.third_name else user_db.third_name
    )
    user_db.phone = user_data.phone if user_data.phone else user_db.phone
    user_db.educational_institution = (
        user_data.educational_institution
        if user_data.educational_institution
        else user_db.educational_institution
    )
    db.add(user_db)
    await db.commit()


async def edit_user_data_db(
    db: AsyncSession, user_data: EditUserSchema, user_id: int, update_user_password: bool
):
    result = (select(User).filter(cast("ColumnElement[bool]", User.id == user_id)))
    user = await db.execute(result)
    user_db = user.scalars().first()
    if update_user_password:
        user_db.hashed_password = pwd_context.hash(user_data.new_password)
    user_db.email = user_data.email if user_data.email else user_db.email
    user_db.first_name = (
        user_data.first_name if user_data.first_name else user_db.first_name
    )
    user_db.second_name = (
        user_data.second_name if user_data.second_name else user_db.second_name
    )
    user_db.third_name = (
        user_data.third_name if user_data.third_name else user_db.third_name
    )
    user_db.phone = user_data.phone if user_data.phone else user_db.phone
    user_db.educational_institution = (
        user_data.educational_institution
        if user_data.educational_institution
        else user_db.educational_institution
    )
    db.add(user_db)
    await db.commit()


async def approve_user_by_id_db(
    db: AsyncSession, user_id: int
):
    await db.execute(
        update(User).where(User.id == user_id).values(is_approved=True)
    )
    await db.commit()


async def get_judges_full_names_by_name_part_db(
    db: AsyncSession, name: str, offset: int, limit: int
) -> list[type(User)] | None:
    names_parts = name.split()
    name_filters = []

    for part in names_parts:
        name_filters.append(
            or_(
                User.first_name.ilike(f"%{part}%"),
                User.second_name.ilike(f"%{part}%"),
                User.third_name.ilike(f"%{part}%"),
            )
        )

    result = select((User)
        .filter(
            and_(
                User.role == UserRole.judge,
                User.is_approved,
                *name_filters
            )
        )
        .offset(offset)
        .limit(limit))
    user = await db.execute(result)
    users_db = user.scalars().all()
    return users_db


async def delete_user_not_approved_db(db: AsyncSession, user_db: User):
    await db.delete(user_db)
    await db.commit()
