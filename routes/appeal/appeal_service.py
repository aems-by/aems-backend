from fastapi import BackgroundTasks, HTTPException
from sqlalchemy.orm import Session
from starlette import status
from starlette.responses import Response

import builtins

from config import get_settings
from db.crud.appeal.appeal import (
    add_appeal_message_db,
    create_appeal_db,
    get_appeal_by_id_db,
    get_appeal_recipients_emails_db,
    get_event_by_id_db,
    get_my_appeals_db,
    get_published_events_db,
    get_user_event_ids_db,
    has_access_to_appeal_db,
    has_my_access_to_appeal_db,
    set_appeal_status_db,
    get_visible_appeals_db,
)
from db.models.appeal import Appeal, AppealMessage
from db.models.user import User
from db.schemas.appeal.appeal_create import AppealCreateSchema
from managers.feedback_manager import FeedbackManager
from managers.mail_manager import MailManager
from managers.token import TokenManager

settings = get_settings()

RECIPIENTS = {Appeal.RECIPIENT_ADMIN, Appeal.RECIPIENT_EVENT}


class AppealService:
    """Обращения пользователей: приём, список для адресатов, ответы и закрытие."""

    def __init__(self, db: Session):
        self.__db = db
        self.__token_manager = TokenManager(db)

    # --- публичные методы -------------------------------------------------

    async def create(
        self,
        data: AppealCreateSchema,
        background_tasks: BackgroundTasks,
        token: str | None = None,
    ) -> dict:
        if data.recipient not in RECIPIENTS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "invalid recipient"},
            )

        # авторизованный автор — привязываем обращение к пользователю,
        # чтобы он видел его в разделе «Мои обращения»
        user_id = None
        if token:
            try:
                decoded_token = self.__token_manager.decode_token(token, Response())
                user_id = decoded_token.user_id
            except HTTPException:
                user_id = None

        event_db = None
        if data.recipient == Appeal.RECIPIENT_EVENT:
            if not data.event_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={"error": "event_id is required"},
                )
            event_db = get_event_by_id_db(self.__db, data.event_id)
            if not event_db:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail={"error": "event not found"},
                )

        appeal_db = create_appeal_db(
            self.__db,
            recipient=data.recipient,
            event_id=event_db.id if event_db else None,
            topic=data.topic,
            full_name=data.full_name,
            phone=data.phone,
            email=data.email,
            text=data.text,
            user_id=user_id,
        )

        await self.__notify_new_appeal(appeal_db, event_db, background_tasks)
        await self.__notify_author_created(appeal_db, event_db, background_tasks)

        return {"message": "appeal created", "id": appeal_db.id}

    def list_events(self) -> list[dict]:
        """Опубликованные мероприятия для выбора получателя в форме."""
        return [
            {"id": event.id, "name": event.name}
            for event in get_published_events_db(self.__db)
        ]

    # --- методы автора (обычный пользователь) ------------------------------

    def my_list(self, response: Response, token: str) -> list[dict]:
        """Обращения, созданные текущим пользователем."""
        decoded_token = self.__token_manager.decode_token(token, response)
        appeals = get_my_appeals_db(self.__db, decoded_token.user_id)
        return [self.__serialize(appeal) for appeal in appeals]

    def my_get(self, response: Response, token: str, appeal_id: int) -> dict:
        decoded_token = self.__token_manager.decode_token(token, response)
        appeal_db = self.__get_my_appeal_with_access(appeal_id, decoded_token)
        return self.__serialize(appeal_db)

    async def my_reply(
        self,
        response: Response,
        token: str,
        appeal_id: int,
        text: str,
        background_tasks: BackgroundTasks,
    ) -> dict:
        """Автор дополняет обращение — адресат снова должен ответить."""
        decoded_token = self.__token_manager.decode_token(token, response)
        appeal_db = self.__get_my_appeal_with_access(appeal_id, decoded_token)

        if appeal_db.status == Appeal.STATUS_CLOSED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": "appeal is closed"},
            )

        sender_name = self.__get_user_full_name(decoded_token.user_id)
        add_appeal_message_db(
            self.__db,
            appeal_id=appeal_db.id,
            sender_role=AppealMessage.SENDER_AUTHOR,
            sender_name=sender_name,
            text=text,
        )
        set_appeal_status_db(self.__db, appeal_db, Appeal.STATUS_NEW)
        self.__db.commit()
        self.__db.refresh(appeal_db)

        await self.__notify_recipients_new_message(
            appeal_db, text, background_tasks=background_tasks
        )
        return self.__serialize(appeal_db)

    def my_close(
        self,
        response: Response,
        token: str,
        appeal_id: int,
    ) -> dict:
        """Автор закрывает своё обращение (вопрос решён)."""
        decoded_token = self.__token_manager.decode_token(token, response)
        appeal_db = self.__get_my_appeal_with_access(appeal_id, decoded_token)

        set_appeal_status_db(self.__db, appeal_db, Appeal.STATUS_CLOSED)
        self.__db.commit()
        self.__db.refresh(appeal_db)
        return self.__serialize(appeal_db)

    # --- методы для адресатов (админ / судья) -----------------------------

    def list(self, response: Response, token: str) -> list[dict]:
        decoded_token = self.__token_manager.decode_token(token, response)
        appeals = get_visible_appeals_db(
            self.__db, decoded_token.user_id, decoded_token.role
        )
        return [self.__serialize(appeal) for appeal in appeals]

    def get(self, response: Response, token: str, appeal_id: int) -> dict:
        decoded_token = self.__token_manager.decode_token(token, response)
        appeal_db = self.__get_appeal_with_access(appeal_id, decoded_token)
        return self.__serialize(appeal_db)

    async def reply(
        self,
        response: Response,
        token: str,
        appeal_id: int,
        text: str,
        background_tasks: BackgroundTasks,
    ) -> dict:
        decoded_token = self.__token_manager.decode_token(token, response)
        appeal_db = self.__get_appeal_with_access(appeal_id, decoded_token)

        if appeal_db.status == Appeal.STATUS_CLOSED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": "appeal is closed"},
            )

        sender_name = self.__get_user_full_name(decoded_token.user_id)
        add_appeal_message_db(
            self.__db,
            appeal_id=appeal_db.id,
            sender_role=decoded_token.role,
            sender_name=sender_name,
            text=text,
        )
        set_appeal_status_db(self.__db, appeal_db, Appeal.STATUS_ANSWERED)
        self.__db.commit()
        self.__db.refresh(appeal_db)

        await self.__notify_author_answer(
            appeal_db, text, closed=False, background_tasks=background_tasks
        )
        return self.__serialize(appeal_db)

    async def close(
        self,
        response: Response,
        token: str,
        appeal_id: int,
        background_tasks: BackgroundTasks,
    ) -> dict:
        decoded_token = self.__token_manager.decode_token(token, response)
        appeal_db = self.__get_appeal_with_access(appeal_id, decoded_token)

        set_appeal_status_db(self.__db, appeal_db, Appeal.STATUS_CLOSED)
        self.__db.commit()
        self.__db.refresh(appeal_db)

        close_text = (
            "Ваше обращение закрыто. Если вопрос не решён, "
            "вы можете создать новое обращение на платформе."
        )
        await self.__notify_author_answer(
            appeal_db, close_text, closed=True, background_tasks=background_tasks
        )
        return self.__serialize(appeal_db)

    # --- внутренние методы ------------------------------------------------

    def __get_appeal_with_access(self, appeal_id: int, decoded_token) -> Appeal:
        appeal_db = get_appeal_by_id_db(self.__db, appeal_id)
        if not appeal_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "appeal not found"},
            )

        has_access = has_access_to_appeal_db(
            self.__db, appeal_db, decoded_token.user_id, decoded_token.role
        )
        if not has_access:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": "forbidden"},
            )
        return appeal_db

    def __get_my_appeal_with_access(self, appeal_id: int, decoded_token) -> Appeal:
        """Доступ автора: только своё обращение."""
        appeal_db = get_appeal_by_id_db(self.__db, appeal_id)
        if not appeal_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "appeal not found"},
            )

        has_access = has_my_access_to_appeal_db(
            self.__db, appeal_db, decoded_token.user_id
        )
        if not has_access:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": "forbidden"},
            )
        return appeal_db

    def __serialize(self, appeal: Appeal) -> dict:
        return {
            "id": appeal.id,
            "recipient": appeal.recipient,
            "event_id": appeal.event_id,
            "event_name": appeal.event.name if appeal.event else None,
            "topic": appeal.topic,
            "full_name": appeal.full_name,
            "phone": appeal.phone,
            "email": appeal.email,
            "text": appeal.text,
            "status": appeal.status,
            "created_at": appeal.created_at,
            "messages": [
                {
                    "id": message.id,
                    "sender_role": message.sender_role,
                    "sender_name": message.sender_name,
                    "text": message.text,
                    "created_at": message.created_at,
                }
                for message in appeal.messages
            ],
        }

    def __get_user_full_name(self, user_id: int) -> str:
        user_db = self.__db.query(User).filter(User.id == user_id).first()
        if not user_db:
            return ""
        return (
            f"{user_db.second_name} {user_db.first_name} {user_db.third_name}".strip()
        )

    # внутри класса имя `list` затеняет встроенный список (метод list) —
    # аннотации после него пишем через builtins.list, как в users_service
    def __get_recipients(self, appeal: Appeal) -> builtins.list[str]:
        """Обращение к администрации -> info@ поддержки, к мероприятию -> владелец + судьи."""
        if appeal.recipient == Appeal.RECIPIENT_ADMIN:
            return [settings.mail_user_sender["login"]]

        receivers = get_appeal_recipients_emails_db(self.__db, appeal)
        return receivers or [settings.mail_user_sender["login"]]

    async def __notify_new_appeal(
        self,
        appeal: Appeal,
        event_db,
        background_tasks: BackgroundTasks,
    ) -> None:
        receivers = self.__get_recipients(appeal)
        if not receivers:
            return

        feedback_manager = FeedbackManager()
        recipient_label = (
            "Администрация портала"
            if appeal.recipient == Appeal.RECIPIENT_ADMIN
            else "Организатор мероприятия"
        )
        body = feedback_manager.form_appeal_notice(
            appeal_id=appeal.id,
            recipient_label=recipient_label,
            topic=appeal.topic,
            full_name=appeal.full_name,
            phone=appeal.phone,
            email=appeal.email,
            text=appeal.text,
            event_name=event_db.name if event_db else None,
        )
        await MailManager().send_general_msg(
            settings.mail_user_sender,
            receivers,
            feedback_manager.subject,
            body,
            background_tasks,
        )

    async def __notify_author_created(
        self,
        appeal: Appeal,
        event_db,
        background_tasks: BackgroundTasks,
    ) -> None:
        feedback_manager = FeedbackManager()
        body = feedback_manager.form_appeal_confirmation(
            appeal_id=appeal.id,
            full_name=appeal.full_name,
            email=appeal.email,
            topic=appeal.topic,
            event_name=event_db.name if event_db else None,
        )
        await MailManager().send_general_msg(
            settings.mail_user_sender,
            [appeal.email],
            feedback_manager.subject,
            body,
            background_tasks,
        )

    async def __notify_recipients_new_message(
        self,
        appeal: Appeal,
        text: str,
        background_tasks: BackgroundTasks,
    ) -> None:
        """Адресат узнаёт, что автор дополнил обращение."""
        receivers = self.__get_recipients(appeal)
        if not receivers:
            return

        feedback_manager = FeedbackManager()
        body = feedback_manager.form_general_message(
            f"Пользователь дополнил обращение №{appeal.id} "
            f"(«{appeal.topic}») на платформе:\n\n{text}"
        )
        await MailManager().send_general_msg(
            settings.mail_user_sender,
            receivers,
            feedback_manager.subject,
            body,
            background_tasks,
        )

    async def __notify_author_answer(
        self,
        appeal: Appeal,
        answer: str,
        closed: bool,
        background_tasks: BackgroundTasks,
    ) -> None:
        feedback_manager = FeedbackManager()
        body = feedback_manager.form_appeal_answer(
            appeal_id=appeal.id,
            topic=appeal.topic,
            answer=answer,
            closed=closed,
        )
        await MailManager().send_general_msg(
            settings.mail_user_sender,
            [appeal.email],
            feedback_manager.subject,
            body,
            background_tasks,
        )
