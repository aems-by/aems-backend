from datetime import datetime, timedelta

from fastapi import BackgroundTasks, HTTPException
from sqlalchemy.orm import Session
from starlette import status
from starlette.responses import Response

from config import get_settings
from db.schemas.user.user_login import UserLoginSchema
from managers.cypher_manager import CypherManager
from managers.email_verification_manager import EmailVerificationManager
from managers.reset_token_manager import ResetTokenManager
from managers.system_notice_manager import SystemNoticeManager
from managers.token import TokenManager
from managers.user import UserManager

settings = get_settings()


class AuthService:
    def __init__(self, db: Session):
        self.__db = db
        self.__user_manager = UserManager(self.__db)
        self.__token_manager = TokenManager(self.__db)
        self.__cypher_manager = CypherManager()

        self.__logged_in_message = "logged in"
        self.__logged_out_message = "logged out"
        self.__authenticated = "authenticated"
        self.__password_reset = "password was reset"
        self.__email_not_verified_error = "email not verified"
        self.__email_verified_message = "email verified"
        self.__code_sent_message = "verification code sent"
        self.__already_verified_message = "email already verified"

    def login(self, response: Response, user_login: UserLoginSchema) -> dict:
        user_db = self.__user_manager.get_user_by_email_or_raise_if_not_found(
            user_login.email
        )

        user_login.password = self.__cypher_manager.decrypt_password(
            user_login.password
        )
        self.__user_manager.check_user_password(user_db, user_login.password)

        # блокировка администратором: вход по паролю закрыт
        self.__user_manager.raise_exception_if_user_is_blocked(user_db.is_blocked)

        # Система одобрения администратором отключена: доступ открывается
        # сразу после подтверждения почты одноразовым кодом.
        if not user_db.email_verified:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": self.__email_not_verified_error},
            )

        self.__create_jwt(response, user_db.id, user_db.role)

        return {
            "message": self.__logged_in_message,
            "is_approved": user_db.is_approved,
            "email_verified": user_db.email_verified,
        }

    def verify_email_code(self, response: Response, email: str, code: str) -> dict:
        """Подтверждение почты одноразовым кодом (после регистрации).

        Успех означает полный доступ: флаги обновляются, а клиент
        сразу авторизуется (JWT в куках) и попадает в личный кабинет.
        """
        user_db = self.__user_manager.get_user_by_email_or_raise_if_not_found(email)
        verification_manager = EmailVerificationManager(self.__db)
        verification_manager.verify_code(user_db, code)

        # одобрение администратором больше не требуется
        if not user_db.is_approved:
            self.__user_manager.approve_user_by_id(user_db.id)
            user_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(
                user_db.id
            )

        self.__create_jwt(response, user_db.id, user_db.role)

        return {
            "message": self.__email_verified_message,
            "logged_in": True,
            "is_approved": user_db.is_approved,
            "email_verified": True,
        }

    def resend_verification_code(
        self, email: str, background_tasks: BackgroundTasks
    ) -> dict[str, str]:
        """Повторная отправка одноразового кода на почту."""
        user_db = self.__user_manager.get_user_by_email_or_raise_if_not_found(email)

        if user_db.email_verified:
            return {"message": self.__already_verified_message}

        verification_manager = EmailVerificationManager(self.__db)
        verification_manager.ensure_resend_allowed(user_db.id)
        code = verification_manager.create_code(user_db.id)

        background_tasks.add_task(
            SystemNoticeManager(self.__db).send_verification_code, user_db.email, code
        )
        return {"message": self.__code_sent_message}

    def login_by_token(self, response: Response, token: str) -> dict[str, str]:
        reset_token_manager = ResetTokenManager(self.__db)

        user_id, token_id = reset_token_manager.validate_reset_token(token)
        user = self.__user_manager.get_user_by_id_or_raise_if_not_found(user_id)

        self.__create_jwt(response, user_id, user.role)
        reset_token_manager.delete_users_token(user_id)

        return {"message": self.__logged_in_message}

    def create_session(self, response: Response, user_id: int, user_role: str):
        """Публичный вход: выпускает JWT и ставит куку Authorization.

        Используется входом по ключу (WebAuthn), где проверка пароля
        не выполняется, но остальные проверки аккаунта те же.
        """
        self.__create_jwt(response, user_id, user_role)

    def logout(self, response: Response, token: str) -> dict[str, str]:
        response.delete_cookie(key="Authorization")
        self.__token_manager.decode_token(token, response)
        token_db = self.__token_manager.get_or_raise_if_not_found(response, token)
        self.__token_manager.delete_token_from_db(token_db)
        return {"message": self.__logged_out_message}

    def authenticate(self, response: Response, token: str):
        self.__token_manager.decode_token(token, response)
        return {"message": self.__authenticated}

    def reset_password(
        self, reset_token: str, new_password: str, new_password_retyped: str
    ):
        reset_token_manager = ResetTokenManager(self.__db)
        user_id, token_id = reset_token_manager.validate_reset_token(reset_token)

        self.__user_manager.create_new_password(
            user_id, new_password, new_password_retyped
        )

        reset_token_manager.delete_users_token(user_id)
        return {"message": self.__password_reset}

    def __create_jwt(
        self,
        response: Response,
        user_id: int,
        user_role: str,
    ):
        token = self.__token_manager.generate_token(user_id, user_role)
        expires = datetime.utcnow() + timedelta(
            days=settings.jwt_token_expiration_time_days + 1
        )
        response.set_cookie(
            key="Authorization",
            value=f"Bearer {token}",
            httponly=True,
            samesite="lax",
            # True — только HTTPS (nginx делает 301 на https://aems.by);
            # на http-тестовом стенде (cookie_secure=False) иначе браузер
            # проигнорирует куку и вход не сохранится
            secure=settings.cookie_secure,
            expires=expires.strftime("%a, %d %b %Y %H:%M:%S GMT"),
        )
