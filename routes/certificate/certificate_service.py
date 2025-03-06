from sqlalchemy.orm import Session
from db.schemas.nomination_event.nomination_event import NominationEventSchema
from managers.certificate_manager import CertificateManager

from managers.participant import ParticipantManager
from managers.team_participant_nomination_event import TeamParticipantNominationEventManager
from utils.retriever_util import Retriever

class CertificateService():
    def __init__(self, db: Session):
        self.__db = db

        self.__participant_manager = ParticipantManager(db)
        self.__certificate_manager = CertificateManager(db)

    def get_all_participants_certificates(
        self, paricipant_email: str
    ):
        participant_db = self.__participant_manager.get_by_email_or_raise_if_not_found(paricipant_email)
        self.__participant_manager.raise_exception_if_not_verified(participant_db.id)

        return self.__certificate_manager.get_all_participants_certificates(participant_db)

    def create_certificate(self, nomination_event: NominationEventSchema, participant_id: int):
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