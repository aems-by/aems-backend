from fastapi import HTTPException
from sqlalchemy.orm import Session
from starlette import status

from datetime import datetime

from db.crud.user.user import (
    get_users_db,
    get_user_by_id_db,
    get_user_by_email_db,
    create_user_db,
    pwd_context,
    get_judges_db,
    get_judges_by_ids_db,
    edit_profile_db,
    edit_user_data_db, get_users_by_name_db,
    get_judges_full_names_by_name_part_db,
    approve_user_by_id_db,
    delete_user_not_approved_db,
    get_emails_db
)
from db.models.user import User
from db.schemas.user.edit_profile import EditProfileSchema
from db.schemas.user.edit_user import EditUserSchema
from db.schemas.user.register import UserRegisterSchema
from db.schemas.user.user import UserSchema
from db.schemas.user.user_full_name import UserFullNameSchema
from db.schemas.user.user_create import UserCreateSchema
from db.schemas.user.user_get import UserGetSchema
from db.schemas.user.user_role import UserRole
from managers.cypher_manager import CypherManager


class UserManager:

    def __init__(self, db: Session):
        self.__db = db

        self.__cypher_manager = CypherManager()

        self.__wrong_secret_error = "wrong secret"
        self.__email_taken_error = "email taken"
        self.__secret_missing_error = "secret missing"
        self.__invalid_role_error = "invalid role"
        self.__invalid_password_error = "invalid password"
        self.__user_not_found_error = "user not found"
        self.__access_denied_error = "you are not allowed to perform this action"
        self.__educational_institution_is_none_error = (
            "educational institution cannot be none for non judge user"
        )
        self.__passwords_dont_match_error = "passwords dont match"
        self.__current_password_is_none_error = "current password is missed"
        self.__judges_not_found_error = (
            "one or more judges presented in judges_ids not found"
        )
        self.__user_not_confirmed_error = "your account is not confirmed"
        self.__user_confirmed_error = "user account is already confirmed"
        self.__user_blocked_error = "user is blocked"
        self.__user_already_blocked_error = "user is already blocked"
        self.__user_not_blocked_error = "user is not blocked"

    def list(self, offset: int, limit: int, is_approved: bool):
        users_db = get_users_db(self.__db, offset, limit, is_approved)
        users = [UserGetSchema.from_orm(user_db) for user_db in users_db]
        return users

    def get_user_by_id_or_raise_if_not_found(self, user_id: int) -> type(User):
        user_db = get_user_by_id_db(self.__db, user_id)
        if not user_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__user_not_found_error},
            )
        return user_db

    def get_user_by_email_or_raise_if_not_found(self, email: str) -> type(User):
        user_db = get_user_by_email_db(self.__db, email)
        if not user_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__user_not_found_error},
            )
        return user_db

    def create_user(self, user: UserCreateSchema | UserRegisterSchema):
        self.raise_exception_if_email_taken(user)
        return create_user_db(self.__db, user)

    def check_user_password(self, user_db: type(User), password: str):
        password_check = pwd_context.verify(password, user_db.hashed_password)
        self.raise_exception_if_password_incorrect(password_check)

    def edit_profile(self, user_data: EditProfileSchema, user_id: int):
        update_user_password = self.user_password_edit(user_data, user_id)
        edit_profile_db(self.__db, user_data, user_id, update_user_password)

    def edit_user_data(self, user_data: EditUserSchema, user_id: int):
        self.raise_exception_if_email_taken(user_data)
        update_user_password = self.user_password_edit(user_data, user_id)
        edit_user_data_db(self.__db, user_data, user_id, update_user_password)

    def approve_user_by_id(self, user_id: int):
        approve_user_by_id_db(self.__db, user_id)

    def user_password_edit(
        self, user_data: EditProfileSchema | EditUserSchema, user_id: int
    ):
        update_user_password = False
        if user_data.new_password:
            user_data.new_password = self.__cypher_manager.decrypt_password(
                user_data.new_password
            )
            user_data.current_password = self.__cypher_manager.decrypt_password(
                user_data.current_password
            )
            user_data.new_password_retyped = self.__cypher_manager.decrypt_password(
                user_data.new_password_retyped
            )

            self.raise_exception_if_current_password_is_none(user_data.current_password)
            self.raise_exception_if_passwords_dont_match(
                user_data.new_password, user_data.new_password_retyped
            )
            user_db = self.get_user_by_id_or_raise_if_not_found(user_id)
            self.check_user_password(user_db, user_data.current_password)
            update_user_password = True
        return update_user_password

    def create_new_password(
        self, user_id: int, new_password: str, new_password_retyped: str
    ):
        new_password = self.__cypher_manager.decrypt_password(new_password)
        new_password_retyped = self.__cypher_manager.decrypt_password(
            new_password_retyped
        )

        self.raise_exception_if_passwords_dont_match(new_password, new_password_retyped)

        user_data = EditProfileSchema(
            new_password=new_password,
        )

        edit_profile_db(self.__db, user_data, user_id, True)

    def get_user_emails(self):
        emails = get_emails_db(self.__db)
        return emails

    def get_judges(self, offset: int, limit: int):
        judges_db = get_judges_db(self.__db, offset, limit)
        judges = [UserGetSchema.from_orm(judge_db) for judge_db in judges_db]
        return judges

    def get_users_by_name(self, name: str, offset: int, limit: int):
        users_db = get_users_by_name_db(self.__db, name, offset, limit)
        users = [UserGetSchema.from_orm(user_db) for user_db in users_db]
        return users

    def get_judges_by_ids(self, judges_ids):
        judges_db = get_judges_by_ids_db(self.__db, judges_ids)
        return judges_db

    def get_judges_full_names_by_name_part(self, name: str, offset: int, limit: int):
        if not name.strip():
            return []

        judges_db = get_judges_full_names_by_name_part_db(self.__db, name, offset, limit)
        judges = [UserFullNameSchema.from_orm(judge_db) for judge_db in judges_db]
        return judges

    def delete_user_not_approved(self, user_db: User):
        delete_user_not_approved_db(self.__db, user_db)

    def raise_exception_if_judges_not_found(self, judges_db, judges_ids):
        if len(judges_db) != len(judges_ids):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__judges_not_found_error},
            )

    def raise_exception_if_current_password_is_none(self, current_password: str):
        if not current_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": self.__current_password_is_none_error},
            )

    def raise_exception_if_passwords_dont_match(
        self, password: str, password_retyped: str
    ):
        if password != password_retyped:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__passwords_dont_match_error},
            )

    def raise_exception_if_email_taken(self, user: UserSchema | EditUserSchema):
        user_db = get_user_by_email_db(self.__db, user.email)
        if user_db:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__email_taken_error},
            )
        
    def check_email(self, email: str):
        user_db = get_user_by_email_db(self.__db, email)
        return user_db is not None

    def raise_exception_if_password_incorrect(self, correct: bool):
        if not correct:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"error": self.__invalid_password_error},
            )

    def raise_exception_if_user_is_not_admin(self, role: str):
        if role != UserRole.admin:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": self.__access_denied_error},
            )

    def raise_exception_if_user_is_not_judge(self, user: UserSchema):
        if user.role != UserRole.judge:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": self.__access_denied_error},
            )

    def raise_exception_if_user_is_not_judge_or_admin(self, user: UserSchema):
        """Личная аналитика: пункт меню виден и судье, и админу."""
        if user.role not in (UserRole.judge, UserRole.admin):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": self.__access_denied_error},
            )

    def raise_exception_if_user_specialist(self, role: str):
        if role == UserRole.specialist:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": self.__access_denied_error},
            )

    def raise_exception_if_user_is_not_approved(self, is_approved: bool):
        if is_approved is False:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": self.__user_not_confirmed_error},
            )

    def raise_exception_if_user_is_approved(self, is_approved: bool):
        if is_approved:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": self.__user_confirmed_error},
            )

    # ------------------------------------------------------------------
    # блокировка администратором
    # ------------------------------------------------------------------
    def raise_exception_if_user_is_blocked(self, is_blocked: bool):
        if is_blocked:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": self.__user_blocked_error},
            )

    def raise_exception_if_already_blocked(self, is_blocked: bool):
        if is_blocked:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__user_already_blocked_error},
            )

    def raise_exception_if_not_blocked(self, is_blocked: bool):
        if not is_blocked:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__user_not_blocked_error},
            )

    def block_user(self, user_db: User, reason: str, admin_db: User):
        user_db.is_blocked = True
        user_db.blocked_reason = reason
        user_db.blocked_by = admin_db.id
        user_db.blocked_by_name = " ".join(
            part
            for part in (
                admin_db.first_name,
                admin_db.second_name,
                admin_db.third_name,
            )
            if part
        )
        user_db.blocked_at = datetime.utcnow()
        self.__db.commit()

    def unblock_user(self, user_db: User):
        user_db.is_blocked = False
        user_db.blocked_reason = None
        user_db.blocked_by = None
        user_db.blocked_by_name = None
        user_db.blocked_at = None
        self.__db.commit()

    def change_user_role(self, user_db: User, role: str):
        """Смена ранга (роли) пользователя; role — значение UserRole."""
        user_db.role = role
        self.__db.commit()
