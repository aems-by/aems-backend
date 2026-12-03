import asyncio

from sqlalchemy.orm import Session
from db.schemas.nomination_event.nomination_event import NominationEventSchema
from managers.certificate_manager import CertificateManager

from fastapi import BackgroundTasks
from managers.nomination_event import NominationEventManager

from managers.participant import ParticipantManager
from managers.system_notice_manager import SystemNoticeManager
from managers.team_participant_nomination_event import TeamParticipantNominationEventManager
from utils.retriever_util import Retriever

class CertificateService():
    def __init__(self, db: Session):
        self.__db = db

        self.__participant_manager = ParticipantManager(db)
        self.__certificate_manager = CertificateManager(db)

    def get_all_participants_certificates(
        self, 
        paricipant_email: str
    ):
        participant_db = self.__participant_manager.get_by_email_or_raise_if_not_found(paricipant_email)
        self.__participant_manager.raise_exception_if_not_verified(participant_db.id)

        return self.__certificate_manager.get_all_participants_certificates(participant_db)

    def get_event_participant_certifiactes(
        self, 
        paricipant_email: str,
        event_name: str,
        nomination_name: str | None
    ):
        participant_db = self.__participant_manager.get_by_email_or_raise_if_not_found(paricipant_email)
        self.__participant_manager.raise_exception_if_not_verified(participant_db.id)

        return self.__certificate_manager.get_event_participant_certifiactes(participant_db, event_name, nomination_name)

    def get_certificate_by_id(
        self,
        certificate_id: int
    ):
        return self.__certificate_manager.get_certificate_by_id(certificate_id)

    def get_certificate_pdf_by_id(
        self,
        certificate_id: int,
        background_tasks: BackgroundTasks,
    ):
        return self.__certificate_manager.get_certificate_pdf_by_id(
            certificate_id, background_tasks
        )

    def get_certificate_in_pdf(
        self, 
        paricipant_email: str,
        event_name: str,
        background_tasks: BackgroundTasks
    ):
        participant_db = self.__participant_manager.get_by_email_or_raise_if_not_found(paricipant_email)
        self.__participant_manager.raise_exception_if_not_verified(participant_db.id)

        return self.__certificate_manager.get_certificate_in_pdf(participant_db, event_name, background_tasks)


    def create_certificate(
        self, 
        nomination_event: NominationEventSchema, 
        participant_id: int
    ):
        retriever = Retriever(self.__db)
        tpne_manager = TeamParticipantNominationEventManager(self.__db)

        event_db, nomination_db, nomination_event_db = retriever.get_event_nomination_nomination_event(nomination_event)
        participant_db = self.__participant_manager.get_by_id_or_raise_if_not_found(participant_id)
        nomination_participant_db = tpne_manager.get_team_participant_by_id_and_nomination_event_or_raise_if_not_found(
            nomination_event_db, participant_db
        )

        return self.__certificate_manager.create_certificate(
            event_db, nomination_db, participant_db, nomination_participant_db,
        )
    
    async def create_certificate_for_each_participant(
        self,
        nomination_event: NominationEventSchema,
        background_tasks: BackgroundTasks
    ):
        retriever = Retriever(self.__db)
        tpne_manager = TeamParticipantNominationEventManager(self.__db)
        nomination_event_manager = NominationEventManager(self.__db)

        event_db, nomination_db, nomination_event_db = retriever.get_event_nomination_nomination_event(nomination_event)
        nomination_event_manager.raise_exception_if_not_found(nomination_event_db)

        nomination_participant_db = tpne_manager.get_team_participants_with_participants_in_nomination_event(nomination_event_db)

        # reportlab — CPU-блокирующая генерация PDF: выполняем в потоке,
        # чтобы не держать event loop (роут async из-за await ниже)
        result = await asyncio.to_thread(
            self.__certificate_manager.create_certificate_for_each_participant,
            event_db,
            nomination_db,
            nomination_participant_db,
        )

        mail_amanager = SystemNoticeManager(self.__db)
        await mail_amanager.send_certificates(event_db, nomination_db, background_tasks)

        return result 
