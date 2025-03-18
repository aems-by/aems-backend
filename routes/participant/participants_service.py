from db.schemas.participant.participant_search_result import ParticipantSearchResultSchema
from fastapi import UploadFile, BackgroundTasks, HTTPException
from starlette.responses import Response

from db.crud.participant.participant import get_participant_by_email_db
from db.schemas.participant.participant_get import ParticipantGetSchema
from db.schemas.participant.participant_update import ParticipantUpdateSchema
from managers.participant import ParticipantManager
from managers.team import TeamManager
from managers.team_participant import TeamParticipantManager
from managers.token import TokenManager
from managers.user import UserManager
from utils.validation_util import Validator
from utils.mappers import base_mapper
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

    async def list_by_owner(
        self, response: Response, token: str, offset: int, limit: int
    ) -> list[ParticipantGetSchema]:
        decoded_token = await self.__token_manager.decode_token(token, response)
        return await self.__participant_manager.list_by_owner(
            offset, limit, decoded_token.user_id
        )

    async def get_participant_stats(
        self, response: Response, token: str, participant_id: int
    ) -> dict[str, str]:
        await self.__token_manager.decode_token(token, response)
        return await self.__participant_manager.get_participant_stats(
            participant_id
        )

    async def get_participant_by_name(
        self, response: Response, token: str, name: str, offset: int, limit: int
    ) -> list[ParticipantGetSchema]:
        decoded_token = await self.__token_manager.decode_token(token, response)
        return await self.__participant_manager.get_participant_by_name(
            decoded_token.user_id, name, offset, limit
        )
    
    async def get_participants_in_system(
        self, response: Response, token: str, name: str, offset: int, limit: int
    ) -> list[ParticipantSearchResultSchema]:
        if not name.strip():
            return []

        await self.__token_manager.decode_token(token, response)
        return await self.__participant_manager.get_participants_in_system(
            name, offset, limit
        )

    async def get_participants_in_team(
        self, response: Response, token: str, team_id: int, name: str, offset: int, limit: int
    ) -> list[ParticipantSearchResultSchema]:
        if name and not name.strip():
            return []

        await self.__token_manager.decode_token(token, response)
        return await self.__participant_manager.get_participants_in_team(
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
        decoded_token = await self.__token_manager.decode_token(token, response)
        await self.__participant_manager.create(
            participant, decoded_token.user_id, photo, background_tasks
        )
        return {"message": self.__participant_created_message}

    async def create_by_excel(
        self,
        response: Response,
        token: str,
        participants_file: UploadFile,
        background_tasks: BackgroundTasks,
    ) -> dict[str, str]:
        decoded_token = await self.__token_manager.decode_token(token, response)
        participants_list = await self.__participant_manager.get_participants_from_excel(
            participants_file
        )
        for participant in participants_list:
            participant_json = self.__participant_manager.prepare_participant_data(participant)
            try:
                await self.__participant_manager.create(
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
    ):
        decoded_token = await self.__token_manager.decode_token(token, response)
        user_db = await self.__user_manager.get_user_by_id_or_raise_if_not_found(
            decoded_token.user_id
        )
        participant_schema = base_mapper.str_to_schema(participant_data, ParticipantUpdateSchema)

        participant_db = await self.__participant_manager.get_by_id_or_raise_if_not_found(
            participant_schema.id
        )

        existing_participant_db = await get_participant_by_email_db(
            self.__db, participant_schema.email
        )
        self.__participant_manager.raise_exception_if_email_taken(
            existing_participant_db
        )

        self.__participant_manager.raise_exception_if_owner_wrong(
            participant_db, user_db
        )
        await self.__participant_manager.update(
            participant_db, participant_schema, photo, background_tasks
        )
        return {"message": self.__participant_updated_message}

    async def email_verification(self, verification_token: str):
        
        participant_id, token_id = await self.__verification_token_manager.validate_verification_token(verification_token)

        await self.__participant_manager.verify_email(
            participant_id
        )

        await self.__verification_token_manager.delete_participants_token(participant_id)
        return {"message": self.__email_verified}
    
    async def get_is_verified(self, response: Response, token: str, participant_id: int):
        await self.__token_manager.decode_token(token, response)
        return await self.__participant_manager.get_is_verified(participant_id)
    
    async def check_email(self, email: str):
        return await self.__participant_manager.check_email(email)