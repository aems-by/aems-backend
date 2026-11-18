from typing import cast
from datetime import datetime

from passlib.context import CryptContext
from sqlalchemy.orm import Session
from sqlalchemy import ColumnElement, and_, desc, or_
from db.models.user import User
from db.schemas.user.edit_profile import EditProfileSchema
from db.schemas.user.edit_user import EditUserSchema
from db.schemas.user.register import UserRegisterSchema
from db.schemas.user.user_create import UserCreateSchema
from db.schemas.user.user_role import UserRole

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def create_user_db(db: Session, user: UserCreateSchema | UserRegisterSchema) -> type(User):
    hashed_password = pwd_context.hash(user.password)
    # Одобрение администратором отключено: учётная запись активна сразу,
    # доступ открывается после подтверждения почты одноразовым кодом.
    consent_given_at = datetime.utcnow() if isinstance(user, UserRegisterSchema) else None
    user_db = User(
        email=user.email,
        hashed_password=hashed_password,
        first_name=user.first_name,
        second_name=user.second_name,
        third_name=user.third_name,
        phone=user.phone,
        educational_institution=user.educational_institution,
        role=user.role,
        is_approved=True,
        email_verified=getattr(user, "email_verified", False),
        personal_data_consent=getattr(user, "personal_data_consent", False),
        user_agreement_accepted=getattr(user, "user_agreement_accepted", False),
        consent_given_at=consent_given_at,
    )
    db.add(user_db)
    db.commit()
    db.refresh(user_db)
    return user_db


def get_users_db(db: Session, offset: int, limit: int, is_approved: bool):
    users_db = (
        db.query(User)
        .filter(cast("ColumnElement[bool]", User.is_approved == is_approved))
        .order_by(desc(cast("ColumnElement[int]", User.id)))
        .offset(offset)
        .limit(limit)
        .all()
    )
    return users_db

def get_emails_db(db: Session):
    emails = db.query(User.email).all()
    return [email[0] for email in emails]


def get_judges_db(db: Session, offset: int, limit: int):
    judges_db = (
        db.query(User)
        .order_by(desc(cast("ColumnElement[int]", User.id)))
        .filter(
            and_(
                User.role == UserRole.judge,
                User.is_approved,
            )
        )
        .offset(offset)
        .limit(limit)
        .all()
    )
    return judges_db


def get_users_by_name_db(
    db: Session, name: str, offset: int, limit: int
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

    users_db = (
        db.query(User)
        .filter(
            and_(
                User.is_approved,
                *name_filters
            )
        )
        .offset(offset)
        .limit(limit)
        .all()
    )
    return users_db


def get_judges_by_ids_db(db: Session, judges_ids: list[int]):
    judges_db = (
        db.query(User)
        .filter(
            and_(
                cast("ColumnElement[bool]", User.role == UserRole.judge),
                User.is_approved,
                User.id.in_(judges_ids),
            )
        )
        .all()
    )
    return judges_db


def get_user_by_email_db(db: Session, email: str) -> type(User) | None:
    user_db = (
        db.query(User).filter(cast("ColumnElement[bool]", User.email == email)).first()
    )
    return user_db


def get_user_by_id_db(db: Session, user_id: int) -> type(User) | None:
    user_db = (
        db.query(User).filter(cast("ColumnElement[bool]", User.id == user_id)).first()
    )
    if user_db:
        return user_db


def edit_profile_db(
    db: Session, user_data: EditProfileSchema, user_id: int, update_user_password: bool
):
    user_db = (
        db.query(User).filter(cast("ColumnElement[bool]", User.id == user_id)).first()
    )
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
    db.commit()


def edit_user_data_db(
    db: Session, user_data: EditUserSchema, user_id: int, update_user_password: bool
):
    user_db = (
        db.query(User).filter(cast("ColumnElement[bool]", User.id == user_id)).first()
    )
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
    db.commit()


def approve_user_by_id_db(
    db: Session, user_id: int
):
    db.query(User).filter(User.id == user_id).update({"is_approved": True})
    db.commit()


def get_judges_full_names_by_name_part_db(
    db: Session, name: str, offset: int, limit: int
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

    users_db = (
        db.query(User)
        .filter(
            and_(
                User.role == UserRole.judge,
                User.is_approved,
                *name_filters
            )
        )
        .offset(offset)
        .limit(limit)
        .all()
    )
    return users_db


def delete_user_not_approved_db(db: Session, user_db: User):
    db.delete(user_db)
    db.commit()
