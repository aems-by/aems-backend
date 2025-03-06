from sqlalchemy.orm import Session
from db.crud.certificate.certificate import create_certifiicate_db, get_certificate_by_filter_db
from db.models.certifiacte import Certificate

from db.models.event import Event
from db.models.nomination import Nomination
from db.models.participant import Participant
from db.models.team_participant_nomination_event import TeamParticipantNominationEvent
from db.schemas.certificate.get_certificate_info import GetCertificateInfoSchema
from managers.participant import ParticipantManager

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
        return self.__to_get_info_list(participant_db, certificates)

    def get_event_participant_certifiactes(
        self, 
        participant_db: type(Participant), 
        event_name: str,
        nomination_name: str | None
    ) -> list[GetCertificateInfoSchema]:
        if nomination_name is None:
            nomination_name = ""

        certificates_db = get_certificate_by_filter_db(
            self.__db, event_name = event_name, nomination_name = nomination_name, participant_id = participant_db.id
        )
        return self.__to_get_info_list(participant_db, certificates_db)

    def get_certificate_by_id(
        self, 
        certificate_id: int
    ) -> GetCertificateInfoSchema:
        certificate_db = get_certificate_by_filter_db(
            self.__db, id = certificate_id, first = True
        )

        participant_manager = ParticipantManager(self.__db)
        participant_db = participant_manager.get_by_id_or_raise_if_not_found(certificate_db.participant_id)

        return self.__to_get_info_list(participant_db, certificate_db)[0]

    def get_all_certificates_from_event(
        self,
        event_id: int
    ):
        certificates_db = get_certificate_by_filter_db(
            self.__db, event_id = event_id
        )
        return certificates_db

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

    def __to_get_info_list(self, participant_db: type(Participant), certificates: type(Certificate)):
        participant_name = " ".join(
            filter(None, [participant_db.first_name, participant_db.second_name, participant_db.third_name])
        ).strip()

        certificates_schema = [certificate_mapper.to_get_info_schema(certificate_db, participant_name) for certificate_db in certificates]
        return certificates_schema
