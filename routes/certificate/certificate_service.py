from sqlalchemy.ext.asyncio import AsyncSession
from db.schemas.nomination_event.nomination_event import NominationEventSchema
from managers.certificate_manager import CertificateManager

from fastapi import BackgroundTasks

from managers.participant import ParticipantManager
from managers.team_participant_nomination_event import TeamParticipantNominationEventManager
from utils.retriever_util import Retriever

class CertificateService():
    def __init__(self, db: AsyncSession):
        self.__db = db

        self.__participant_manager = ParticipantManager(db)
        self.__certificate_manager = CertificateManager(db)

    async def get_all_participants_certificates(
        self, 
        paricipant_email: str
    ):
        participant_db = await self.__participant_manager.get_by_email_or_raise_if_not_found(paricipant_email)
        await self.__participant_manager.raise_exception_if_not_verified(participant_db.id)

        return await self.__certificate_manager.get_all_participants_certificates(participant_db)

    async def get_event_participant_certifiactes(
        self, 
        paricipant_email: str,
        event_name: str,
        nomination_name: str | None
    ):
        participant_db = await self.__participant_manager.get_by_email_or_raise_if_not_found(paricipant_email)
        await self.__participant_manager.raise_exception_if_not_verified(participant_db.id)

        return await self.__certificate_manager.get_event_participant_certifiactes(participant_db, event_name, nomination_name)

    async def get_certificate_by_id(
        self,
        certificate_id: int
    ):
        return await self.__certificate_manager.get_certificate_by_id(certificate_id)

    async def get_certificate_in_pdf(
        self, 
        paricipant_email: str,
        event_name: str,
        background_tasks: BackgroundTasks
    ):
        participant_db = await self.__participant_manager.get_by_email_or_raise_if_not_found(paricipant_email)
        await self.__participant_manager.raise_exception_if_not_verified(participant_db.id)

        return await self.__certificate_manager.get_certificate_in_pdf(participant_db, event_name, background_tasks)


    async def create_certificate(
        self, 
        nomination_event: NominationEventSchema, 
        participant_id: int
    ):
        retriever = Retriever(self.__db)
        tpne_manager = TeamParticipantNominationEventManager(self.__db)

        event_db, nomination_db, nomination_event_db = await retriever.get_event_nomination_nomination_event(nomination_event)
        participant_db = await self.__participant_manager.get_by_id_or_raise_if_not_found(participant_id)
        nomination_participant_db = await tpne_manager.get_team_participant_by_id_and_nomination_event_or_raise_if_not_found(
            nomination_event_db, participant_db
        )

        return await self.__certificate_manager.create_certificate(
            event_db, nomination_db, participant_db, nomination_participant_db,
        )
    
    async def create_certificate_for_each_participant(
        self,
        nomination_event: NominationEventSchema,
    ):
        retriever = Retriever(self.__db)
        tpne_manager = TeamParticipantNominationEventManager(self.__db)

        event_db, nomination_db, nomination_event_db = await retriever.get_event_nomination_nomination_event(nomination_event)
        nomination_participant_db = await tpne_manager.get_team_participants_with_participants_in_nomination_event(nomination_event_db)

        return await  self.__certificate_manager.create_certificate_for_each_participant(
            event_db, nomination_db, nomination_participant_db
        )        
