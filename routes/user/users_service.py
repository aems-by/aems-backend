import builtins

from fastapi import BackgroundTasks, HTTPException
from sqlalchemy.orm import Session
from starlette import status
from starlette.responses import Response

from db.crud.token.token import delete_tokens_by_user_id_db
from db.crud.organizer.organizer import get_organizer_by_name_db
from db.models.user import User
from db.schemas.organizer.organizer_create import OrganizerCreateSchema
from db.schemas.user.edit_profile import EditProfileSchema
from db.schemas.user.edit_user import EditUserSchema
from db.schemas.user.register import UserRegisterSchema
from db.schemas.user.user import UserSchema
from db.schemas.user.user_block import UserBlockSchema, UserUnblockSchema
from db.schemas.user.user_role import UserRole
from db.schemas.user.user_role_change import UserRoleChangeSchema
from db.schemas.user.user_create import UserCreateSchema
from db.schemas.user.user_get import UserGetSchema
from db.schemas.user.user_full_name import UserFullNameSchema
from managers.cypher_manager import CypherManager
from managers.email_verification_manager import EmailVerificationManager
from managers.organizer import OrganizerManager
from managers.system_notice_manager import SystemNoticeManager
from managers.token import TokenManager
from managers.user import UserManager


class UsersService:

    def __init__(self, db: Session):
        self.__db = db
        self.__user_manager = UserManager(self.__db)
        self.__token_manager = TokenManager(self.__db)
        self.__organizer_manager = OrganizerManager(self.__db)

        self.__user_created_message = "user created"
        self.__profile_updated_message = "profile updated"
        self.__user_data_updated_message = "user data updated"
        self.__user_deleted_message = "user deleted"
        self.__user_blocked_message = "user blocked"
        self.__user_unblocked_message = "user unblocked"
        self.__user_role_changed_message = "user role changed"

    def create_user(
        self, response: Response, user: UserCreateSchema, token: str
    ) -> dict[str, str]:
        decoded_token = self.__token_manager.decode_token(token, response)
        self.__user_manager.raise_exception_if_user_is_not_admin(decoded_token.role)
        self.__user_manager.create_user(user)

        organizer_db = get_organizer_by_name_db(self.__db, user.educational_institution)
        if not organizer_db:
            organizer_schema = OrganizerCreateSchema(name=user.educational_institution)
            self.__organizer_manager.create(organizer_schema)

        return {"message": self.__user_created_message}

    def register(
        self, user: UserRegisterSchema, background_tasks: BackgroundTasks
    ) -> dict[str, str]:
        user_db = self.__user_manager.create_user(user)

        # Пользователь подтверждает почту одноразовым кодом из письма,
        # после чего входит в личный кабинет (разделы откроются после
        # одобрения данных администратором).
        verification_manager = EmailVerificationManager(self.__db)
        code = verification_manager.create_code(user_db.id)
        background_tasks.add_task(
            SystemNoticeManager(self.__db).send_verification_code, user_db.email, code
        )
        return {"message": self.__user_created_message}
    
    def check_email(self, email: str):
        return self.__user_manager.check_email(email)

    def get_user_data(self, response: Response, token: str) -> UserGetSchema:
        decoded_token = self.__token_manager.decode_token(token, response)

        user_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(
            decoded_token.user_id
        )
        self.__token_manager.get_or_raise_if_not_found(response, token)
        return user_db

    def list(
        self, response: Response, token: str, offset: int, limit: int, is_approved: bool
    ) -> list[UserGetSchema]:
        decoded_token = self.__token_manager.decode_token(token, response)
        self.__user_manager.raise_exception_if_user_is_not_admin(decoded_token.role)

        return self.__user_manager.list(offset, limit, is_approved)

    def get_judges(self, response: Response, token: str, offset: int, limit: int) -> builtins.list[UserGetSchema]:
        decoded_token = self.__token_manager.decode_token(token, response)
        self.__user_manager.raise_exception_if_user_is_not_admin(decoded_token.role)

        return self.__user_manager.get_judges(offset, limit)

    def get_my_analytics(
        self, response: Response, token: str, period: str = "all"
    ) -> dict:
        """Личная аналитика судьи: видит только собственные метрики."""
        from db.crud.user.analytics import get_judge_analytics_db

        decoded_token = self.__token_manager.decode_token(token, response)
        user_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(
            decoded_token.user_id
        )
        self.__user_manager.raise_exception_if_user_is_not_judge_or_admin(user_db)

        return get_judge_analytics_db(self.__db, decoded_token.user_id, period)

    def get_users_by_name(
        self, response: Response, token: str, name: str, offset: int, limit: int
    ) -> builtins.list[UserSchema]:
        decoded_token = self.__token_manager.decode_token(token, response)
        self.__user_manager.raise_exception_if_user_is_not_admin(decoded_token.role)

        return self.__user_manager.get_users_by_name(name, offset, limit)

    def get_judges_full_names_by_name_part(self, response: Response, token: str, name: str, offset: int, limit: int
    ) -> builtins.list[UserFullNameSchema]:
        self.__token_manager.decode_token(token, response)
        return self.__user_manager.get_judges_full_names_by_name_part(name, offset, limit)

    def edit_profile(
        self, response: Response, token: str, user_data: EditProfileSchema
    ):
        decoded_token = self.__token_manager.decode_token(token, response)
        self.__user_manager.edit_profile(user_data, decoded_token.user_id)
        return {"message": self.__profile_updated_message}

    def edit_user_data(
        self, response: Response, token: str, user_data: EditUserSchema, user_id: int
    ):
        decoded_token = self.__token_manager.decode_token(token, response)
        user_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(
            decoded_token.user_id
        )
        self.__user_manager.raise_exception_if_user_is_not_admin(user_db.role)
        self.__user_manager.edit_user_data(user_data, user_id)
        return {"message": self.__user_data_updated_message}

    def approve_user_by_id(
        self, response: Response, token: str, user_id: int, background_tasks: BackgroundTasks
    ):
        decoded_token = self.__token_manager.decode_token(token, response)
        user_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(
            decoded_token.user_id
        )
        self.__user_manager.raise_exception_if_user_is_not_admin(user_db.role)

        user_to_approve_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(user_id)
        self.__user_manager.raise_exception_if_user_is_approved(user_to_approve_db.is_approved)

        self.__user_manager.approve_user_by_id(user_id)

        # письмо «данные подтверждены» — фоном, чтобы не тормозить ответ
        background_tasks.add_task(
            SystemNoticeManager(self.__db).send_user_approval_notice,
            user_to_approve_db.email,
        )
        return {"message": self.__user_data_updated_message}

    def get_user_by_id(self, response: Response, token: str, user_id: int):
        decoded_token = self.__token_manager.decode_token(token, response)
        # IDOR-фикс: чужие данные (PII) видит только администратор;
        # обычный пользователь — только свой профиль.
        if decoded_token.user_id != user_id:
            current_user_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(
                decoded_token.user_id
            )
            self.__user_manager.raise_exception_if_user_is_not_admin(
                current_user_db.role
            )
        user_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(user_id)
        user = UserGetSchema(
            id=user_db.id,
            email=user_db.email,
            first_name=user_db.first_name,
            second_name=user_db.second_name,
            third_name=user_db.third_name,
            phone=user_db.phone,
            role=user_db.role,
            educational_institution=user_db.educational_institution,
            is_approved=user_db.is_approved,
            email_verified=user_db.email_verified,
            is_blocked=user_db.is_blocked,
            blocked_reason=user_db.blocked_reason,
            blocked_by=user_db.blocked_by,
            blocked_by_name=user_db.blocked_by_name,
            blocked_at=user_db.blocked_at,
        )
        return user

    def delete_user_not_approved(
        self, response: Response, token: str, user_id: int
    ):
        decoded_token = self.__token_manager.decode_token(token, response)
        user_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(
            decoded_token.user_id
        )
        self.__user_manager.raise_exception_if_user_is_not_admin(user_db.role)

        user_to_delete_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(user_id)
        self.__user_manager.raise_exception_if_user_is_approved(user_to_delete_db.is_approved)

        self.__user_manager.delete_user_not_approved(user_to_delete_db)
        return {"message": self.__user_deleted_message}

    # ------------------------------------------------------------------
    # блокировка/разблокировка администратором
    # ------------------------------------------------------------------
    def block_user(self, response: Response, token: str, data: UserBlockSchema):
        admin_db = self.__require_admin(response, token)

        # сначала дешёвые проверки, потом повторная аутентификация
        reason = (data.reason or "").strip()
        if not reason:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "block reason is required"},
            )

        user_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(
            data.user_id
        )
        if user_db.id == admin_db.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "cannot block yourself"},
            )
        self.__user_manager.raise_exception_if_already_blocked(user_db.is_blocked)

        self.__verify_reauth(admin_db, data.reauth)

        self.__user_manager.block_user(user_db, reason, admin_db)
        # активные сессии заблокированного — закрываем
        delete_tokens_by_user_id_db(self.__db, user_db.id)
        return {"message": self.__user_blocked_message}

    def unblock_user(self, response: Response, token: str, data: UserUnblockSchema):
        admin_db = self.__require_admin(response, token)

        user_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(
            data.user_id
        )
        self.__user_manager.raise_exception_if_not_blocked(user_db.is_blocked)

        self.__verify_reauth(admin_db, data.reauth)

        self.__user_manager.unblock_user(user_db)
        return {"message": self.__user_unblocked_message}

    def change_user_role(
        self, response: Response, token: str, data: UserRoleChangeSchema
    ) -> dict[str, str]:
        """Смена ранга (роли) администратором: admin / judge / specialist."""
        admin_db = self.__require_admin(response, token)

        try:
            new_role = UserRole(data.role)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "invalid role"},
            )

        user_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(
            data.user_id
        )
        if user_db.id == admin_db.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "cannot change your own role"},
            )
        if user_db.role == new_role.value:
            # ранг уже установлен — ничего не меняем, но не ругаемся
            return {"message": self.__user_role_changed_message}

        self.__user_manager.change_user_role(user_db, new_role.value)
        # роль зашита в JWT — закрываем активные сессии пользователя,
        # чтобы старые права не действовали до перелогина
        delete_tokens_by_user_id_db(self.__db, user_db.id)
        return {"message": self.__user_role_changed_message}

    def __require_admin(self, response: Response, token: str) -> User:
        decoded_token = self.__token_manager.decode_token(token, response)
        admin_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(
            decoded_token.user_id
        )
        self.__user_manager.raise_exception_if_user_is_not_admin(admin_db.role)
        return admin_db

    def __verify_reauth(self, admin_db: User, reauth) -> None:
        """Повторная аутентификация админа: пароль ЛИБО ключ WebAuthn."""
        if reauth.type == "password":
            if not reauth.password:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={"error": "reauth password is required"},
                )
            password = CypherManager().decrypt_password(reauth.password)
            self.__user_manager.check_user_password(admin_db, password)
            return

        if reauth.type == "webauthn":
            if not reauth.response:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={"error": "reauth credential is required"},
                )
            # ленивый импорт — webauthn_service тянет auth_service
            from routes.auth.webauthn_service import WebauthnService

            WebauthnService(self.__db).reauth_verify(admin_db.id, reauth.response)
            return

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "invalid reauth type"},
        )
