from db.schemas.participant.participant_search_result import ParticipantSearchResultSchema
from fastapi import UploadFile, BackgroundTasks, HTTPException, Request
from starlette.responses import Response

from db.crud.participant.participant import get_participant_by_email_db
from db.crud.certificate.certificate import get_certificate_by_filter_db
from db.models.event import Event
from db.schemas.participant.participant_create import ParticipantCreateSchema
from db.schemas.participant.participant_get import ParticipantGetSchema
from db.schemas.participant.participant_update import ParticipantUpdateSchema
from managers.participant import ParticipantManager
from managers.participant_transfer_manager import ParticipantTransferManager
from managers.system_notice_manager import SystemNoticeManager
from managers.team import TeamManager
from managers.team_participant import TeamParticipantManager
from managers.token import TokenManager
from managers.user import UserManager
from utils.validation_util import Validator
from utils.mappers import base_mapper
from utils.ip_access import has_foreign_access
from managers.verification_token_manager import VerificationTokenManager

class ParticipantsService:

    def __init__(self, db):
        self.__db = db
        
        self.__token_manager = TokenManager(db)
        self.__participant_manager = ParticipantManager(db)
        self.__team_manager = TeamManager(db)
        self.__team_participant = TeamParticipantManager(db)
        self.__validator = Validator(db)
        self.__user_manager = UserManager(db)
        self.__verification_token_manager = VerificationTokenManager(db)

        self.__participant_created_message = "participant created"
        self.__participants_created_message = "participants created"
        self.__participant_updated_message = "participant updated"
        self.__participant_hidden_message = "participant hidden"
        self.__email_verified = 'email verified'
        self.__transfer_code_sent_message = "transfer code sent"
        self.__transfer_code_verified_message = "transfer code verified"
        self.__participant_transferred_message = "participant transferred"

    def list_by_owner(
        self,
        response: Response,
        token: str,
        offset: int,
        limit: int,
        request: Request,
    ) -> list[ParticipantGetSchema]:
        decoded_token = self.__token_manager.decode_token(token, response)
        # администратор с адреса полного доступа (201.58.181.127) видит
        # всех участников системы, чужие — только с этого адреса
        if has_foreign_access(request, decoded_token.role):
            return self.__participant_manager.list_all(offset, limit)
        return self.__participant_manager.list_by_owner(
            offset, limit, decoded_token.user_id
        )

    def get_participant_stats(
        self, response: Response, token: str, participant_id: int
    ) -> dict[str, str]:
        self.__token_manager.decode_token(token, response)
        return self.__participant_manager.get_participant_stats(
            participant_id
        )

    def get_public_card(self, token: str | None, participant_id: int) -> dict:
        """Публичная карточка участника.

        Доступна без авторизации; email отдаётся только авторизованному
        пользователю.
        """
        data = self.__participant_manager.get_participant_stats(participant_id)

        include_email = False
        if token:
            try:
                self.__token_manager.decode_token(token, Response())
                include_email = True
            except HTTPException:
                include_email = False

        participant = data.get("participant") or {}
        if not include_email:
            participant.pop("email", None)
        data["participant"] = participant

        # сертификаты участника (источник блока «Сертификаты»)
        certificates = get_certificate_by_filter_db(
            self.__db, participant_id=participant_id
        )

        # id мероприятий по названию — чтобы на карточке название
        # мероприятия было кликабельной ссылкой
        certificate_event_names = {
            certificate.event_name
            for certificate in certificates
            if certificate.event_name
        }
        event_id_by_name = {}
        if certificate_event_names:
            event_id_by_name = dict(
                self.__db.query(Event.name, Event.id)
                .filter(Event.name.in_(certificate_event_names))
                .all()
            )

        data["certificates"] = [
            {
                "id": certificate.id,
                "event_name": certificate.event_name,
                "event_id": event_id_by_name.get(certificate.event_name),
                "nomination_name": certificate.nomination_name,
                "event_start_date": certificate.event_start_date,
                "event_end_date": certificate.event_end_date,
                "participant_educational_institution": (
                    certificate.participant_educational_institution
                ),
            }
            for certificate in certificates
        ]
        return data

    def get_participant_by_name(
        self,
        response: Response,
        token: str,
        name: str,
        offset: int,
        limit: int,
        request: Request,
    ) -> list[ParticipantGetSchema]:
        decoded_token = self.__token_manager.decode_token(token, response)
        # поиск по чужим участникам — только для администратора
        # с адреса полного доступа
        user_id = (
            None
            if has_foreign_access(request, decoded_token.role)
            else decoded_token.user_id
        )
        return self.__participant_manager.get_participant_by_name(
            user_id, name, offset, limit
        )

    def get_participants_in_system(
        self,
        response: Response,
        token: str,
        name: str,
        offset: int,
        limit: int,
    ) -> list[ParticipantSearchResultSchema]:
        if not name.strip():
            return []

        # поиск по всей системе: карточки всех участников, а не только
        # созданных текущим пользователем (бейдж «создан другим
        # пользователем» фронт ставит по creator_id)
        self.__token_manager.decode_token(token, response)
        return self.__participant_manager.get_participants_in_system(
            name, offset, limit, None
        )

    def get_participants_in_team(
        self, response: Response, token: str, team_id: int, name: str, offset: int, limit: int
    ) -> list[ParticipantSearchResultSchema]:
        if name and not name.strip():
            return []

        self.__token_manager.decode_token(token, response)
        return self.__participant_manager.get_participants_in_team(
            team_id, name, offset, limit
        )

    async def create(
        self,
        response: Response,
        token: str,
        participant: str,
        photo: UploadFile,
        background_tasks: BackgroundTasks,
    ) -> dict[str, str]:
        decoded_token = self.__token_manager.decode_token(token, response)
        await self.__participant_manager.create(
            participant, decoded_token.user_id, photo, background_tasks
        )
        return {"message": self.__participant_created_message}

    def create_by_excel(
        self,
        response: Response,
        token: str,
        participants_file: UploadFile,
        background_tasks: BackgroundTasks,
    ) -> dict[str, str]:
        decoded_token = self.__token_manager.decode_token(token, response)
        participants_list = self.__participant_manager.get_participants_from_excel(
            participants_file
        )
        for participant in participants_list:
            participant_json = self.__participant_manager.prepare_participant_data(participant)
            try:
                self.__participant_manager.create(
                    participant_json, decoded_token.user_id, None, background_tasks
                )
            except HTTPException as e:
                if e.status_code == 409:
                    continue
        return {"message": self.__participants_created_message}

    async def update(
        self,
        response: Response,
        token: str,
        participant_data: str,
        photo: UploadFile,
        background_tasks: BackgroundTasks,
        request: Request,
    ):
        decoded_token = self.__token_manager.decode_token(token, response)
        user_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(
            decoded_token.user_id
        )
        participant_schema = base_mapper.str_to_schema(participant_data, ParticipantUpdateSchema)

        participant_db = self.__participant_manager.get_by_id_or_raise_if_not_found(
            participant_schema.id
        )

        # сначала проверка доступа к записи: чужой участник без
        # адреса полного доступа получает 403, а не 409 по email
        self.__participant_manager.raise_exception_if_owner_wrong(
            participant_db,
            user_db,
            has_foreign_access(request, decoded_token.role),
        )

        # бейдж-иконки ставит и снимает только администратор
        # с адреса полного доступа (201.58.181.127)
        if participant_schema.badges is not None and not has_foreign_access(
            request, decoded_token.role
        ):
            raise HTTPException(
                status_code=403,
                detail={"error": "full access ip required for badges"},
            )

        existing_participant_db = get_participant_by_email_db(
            self.__db, participant_schema.email
        )
        self.__participant_manager.raise_exception_if_email_taken(
            existing_participant_db
        )
        await self.__participant_manager.update(
            participant_db, participant_schema, photo, background_tasks
        )
        return {"message": self.__participant_updated_message}

    def email_verification(self, verification_token: str):
        
        participant_id, token_id = self.__verification_token_manager.validate_verification_token(verification_token)

        self.__participant_manager.verify_email(
            participant_id
        )

        self.__verification_token_manager.delete_participants_token(participant_id)
        return {"message": self.__email_verified}
    
    def get_is_verified(self, response: Response, token: str, participant_id: int):
        self.__token_manager.decode_token(token, response)
        return self.__participant_manager.get_is_verified(participant_id)
    
    def check_email(self, email: str):
        return self.__participant_manager.check_email(email)

    # --- передача участника другому пользователю ---------------------------

    def transfer_check(
        self,
        response: Response,
        token: str,
        participant_id: int,
        recipient_email: str,
        background_tasks: BackgroundTasks,
        request: Request,
    ) -> dict[str, str]:
        """Шаг 1: проверка получателя и отправка одноразового кода."""
        decoded_token = self.__token_manager.decode_token(token, response)
        participant_db = self.__participant_manager.get_by_id_or_raise_if_not_found(
            participant_id
        )
        # передавать может только владелец записи (администратор с
        # адресом полного доступа — и чужие тоже)
        user_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(
            decoded_token.user_id
        )
        self.__participant_manager.raise_exception_if_owner_wrong(
            participant_db,
            user_db,
            has_foreign_access(request, decoded_token.role),
        )

        transfer_manager = ParticipantTransferManager(self.__db)
        recipient_db = transfer_manager.resolve_recipient(
            decoded_token.user_id, recipient_email
        )
        sender_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(
            decoded_token.user_id
        )
        code = transfer_manager.create_code(
            participant_id, decoded_token.user_id, recipient_db.id
        )

        participant_name = (
            f"{participant_db.second_name} {participant_db.first_name}"
            + (f" {participant_db.third_name}" if participant_db.third_name else "")
        )
        background_tasks.add_task(
            SystemNoticeManager(self.__db).send_participant_transfer_code,
            sender_db.email,
            participant_name,
            recipient_db.email,
            code,
        )
        return {
            "message": self.__transfer_code_sent_message,
            "recipient_name": f"{recipient_db.second_name} {recipient_db.first_name}",
        }

    def transfer_verify(
        self, response: Response, token: str, participant_id: int, code: str
    ) -> dict[str, str]:
        """Шаг 2: проверка введённого кода (одноразово, без передачи)."""
        decoded_token = self.__token_manager.decode_token(token, response)
        transfer_manager = ParticipantTransferManager(self.__db)
        transfer_manager.verify_code(participant_id, decoded_token.user_id, code)
        return {"message": self.__transfer_code_verified_message}

    def transfer_confirm(
        self,
        response: Response,
        token: str,
        participant_id: int,
        background_tasks: BackgroundTasks,
    ) -> dict[str, str]:
        """Шаг 3: фактическая передача участника после подтверждения."""
        decoded_token = self.__token_manager.decode_token(token, response)
        transfer_manager = ParticipantTransferManager(self.__db)
        participant_db, recipient_db = transfer_manager.transfer(
            participant_id, decoded_token.user_id
        )

        sender_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(
            decoded_token.user_id
        )
        participant_name = (
            f"{participant_db.second_name} {participant_db.first_name}"
            + (f" {participant_db.third_name}" if participant_db.third_name else "")
        )
        background_tasks.add_task(
            SystemNoticeManager(self.__db).send_participant_transfer_notice,
            recipient_db.email,
            participant_name,
            sender_db.email,
        )
        return {"message": self.__participant_transferred_message}