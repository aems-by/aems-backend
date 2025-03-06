from sqlalchemy.orm import Session
from db.crud.certificate.certificate import create_certifiicate_db, get_certificate_by_filter_db

from db.models.event import Event
from db.models.nomination import Nomination
from db.models.participant import Participant
from db.models.team_participant_nomination_event import TeamParticipantNominationEvent
from db.schemas.certificate.get_certificate_info import GetCertificateInfoSchema

from utils.mappers import certificate_mapper


class CertificateManager():
    def __init__(self, db: Session):
        self.__db = db

        self.__certificate_created = "certificate was successfully created"

    def get_all_participants_certificates(
        self, 
        participant_db: type(Participant)
    ) -> list[GetCertificateInfoSchema]:
        certificates = get_certificate_by_filter_db(
            self.__db, participant_id = participant_db.id
        )
        participant_name = " ".join(
            filter(
                None, [participant_db.first_name, participant_db.second_name, participant_db.third_name]
            )).strip()
            
        certificates_schema = [certificate_mapper.to_get_info_schema(certificate_db, participant_name) for certificate_db in certificates]
        return certificates_schema

    def get_event_participant_certifiactes(
        self, 
        participant_id: int, 
        event_name: str
    ):
        return 

    def get_event_nomination_participant(
        self, 
        participant_id: int, 
        event_name: str, 
        nomination_name: str
    ):
        pass

    def get_certificate_by_id(
        self, 
        certificate_id: int
    ):
        pass

    def create_certificate(
        self, 
        event_db: type(Event), 
        nomination_db: type(Nomination), 
        participant_db: type(Participant), 
        nomination_participant_db: type(TeamParticipantNominationEvent)
    ):
        certificate_model = certificate_mapper.to_model(
            event_db, nomination_db.name, nomination_participant_db.educational_institution, participant_db.id
        )
        create_certifiicate_db(self.__db, certificate_model)
        return {"message": self.__certificate_created}
