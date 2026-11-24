from datetime import datetime
import os
import zipfile
from sqlalchemy.orm import Session
from db.crud.certificate.certificate import create_certificate_batch_db, create_certificate_db, get_certificate_by_filter_db
from db.models.certifiacte import Certificate
from db.models.event import Event
from db.models.nomination import Nomination
from db.models.participant import Participant
from db.models.team_participant_nomination_event import TeamParticipantNominationEvent

from fastapi import BackgroundTasks, HTTPException
from managers.file_manager import FileManager
from starlette.responses import FileResponse
from starlette import status
from db.schemas.certificate.get_certificate_info import GetCertificateInfoSchema

from managers.feedback_manager import FeedbackManager
from managers.participant import ParticipantManager

from utils.mappers import certificate_mapper


class CertificateManager():
    def __init__(self, db: Session):
        self.__db = db

        self.__certificate_created = "certificate was successfully created"
        self.__certificate_not_found = "certificate not found"

    def get_all_participants_certificates(
        self, 
        participant_db: type(Participant)
    ) -> list[GetCertificateInfoSchema]:
        certificates = get_certificate_by_filter_db(
            self.__db, participant_id = participant_db.id
        )
        self.raise_exception_if_not_found(certificates)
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
        self.raise_exception_if_not_found(certificates_db)
        return self.__to_get_info_list(participant_db, certificates_db)

    def get_certificate_by_id(
        self, 
        certificate_id: int
    ) -> GetCertificateInfoSchema:
        certificate_db = get_certificate_by_filter_db(
            self.__db, id = certificate_id, first = True
        )
        self.raise_exception_if_not_found(certificate_db)

        participant_manager = ParticipantManager(self.__db)
        participant_db = participant_manager.get_by_id_or_raise_if_not_found(certificate_db.participant_id)
        participant_name = " ".join(
            filter(None, [participant_db.second_name, participant_db.first_name, participant_db.third_name])
        ).strip()

        return certificate_mapper.to_get_info_schema(certificate_db, participant_name, participant_db.id)

    def get_all_certificates_from_event_nomination(
        self,
        event_name: str,
        nomination_name: str
    ):
        certificates_db = get_certificate_by_filter_db(
            self.__db, event_name = event_name, nomination_name = nomination_name
        )
        self.raise_exception_if_not_found(certificates_db)

        certifiacte_schemas = []
        participant_manager = ParticipantManager(self.__db)

        for certifiacte in certificates_db:
            participant_db = participant_manager.get_by_id_or_raise_if_not_found(certifiacte.participant_id)
            participant_name = " ".join(
                filter(None, [participant_db.second_name, participant_db.first_name, participant_db.third_name])
            ).strip()

            certifiacte_schemas.append(
                certificate_mapper.to_get_info_schema(certifiacte, participant_name, participant_db.id)
            )
        return certifiacte_schemas

    def get_certificate_pdf_by_id(
        self,
        certificate_id: int,
        background_tasks: BackgroundTasks,
    ) -> FileResponse:
        """PDF одного диплома по его номеру (для кнопки «Скачать PDF»
        на публичной странице проверки)."""
        certificate_db = get_certificate_by_filter_db(
            self.__db, id=certificate_id, first=True
        )
        self.raise_exception_if_not_found(certificate_db)

        participant_manager = ParticipantManager(self.__db)
        participant_db = participant_manager.get_by_id_or_raise_if_not_found(
            certificate_db.participant_id
        )
        participant_name = " ".join(
            filter(
                None,
                [
                    participant_db.second_name,
                    participant_db.first_name,
                    participant_db.third_name,
                ],
            )
        ).strip()

        schema = certificate_mapper.to_get_info_schema(
            certificate_db, participant_name, participant_db.id
        )

        file_path = (
            f"certificate_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S-%f')}.pdf"
        )
        FeedbackManager().create_certificate_pdf(file_path, schema)
        FileManager().delete_file(file_path, background_tasks)

        return FileResponse(
            file_path,
            media_type="application/pdf",
            filename=f"certificate_{certificate_id}.pdf",
        )

    def get_certificate_in_pdf(
        self,
        participant_db: type(Participant), 
        event_name: str,
        background_tasks: BackgroundTasks
    ):
        certificates_db =  certificates_db = get_certificate_by_filter_db(
            self.__db, event_name = event_name, participant_id = participant_db.id
        )
        self.raise_exception_if_not_found(certificates_db)

        certificates_schemas = self.__to_get_info_list(participant_db, certificates_db)

        file_manager = FileManager()
        file_paths = []

        for certificate in certificates_schemas:
            feedback_manager = FeedbackManager()
            file_path = f"certificate_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.pdf"
            feedback_manager.create_certificate_pdf(file_path, certificate)
            file_paths.append(file_path)
            file_manager.delete_file(file_path, background_tasks)

        zip_filename =  f"certificates_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.zip"
        with zipfile.ZipFile(zip_filename, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for file_path in file_paths:
                zipf.write(file_path, os.path.basename(file_path))
                
        file_manager.delete_file(zip_filename, background_tasks)
        
        return FileResponse(zip_filename, media_type="application/zip", filename=zip_filename)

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
        create_certificate_db(self.__db, certificate_model)
        return {"message": self.__certificate_created}

    def create_certificate_for_each_participant(
        self,
        event_db: type(Event),
        nomination_db: type(Nomination),
        participants: list[TeamParticipantNominationEvent]
    ):
        certificates = [certificate_mapper.to_model(
            event_db, nomination_db.name, nomination_participant.educational_institution, nomination_participant.id)
            for nomination_participant in participants
        ]
        create_certificate_batch_db(self.__db, certificates)
        return {"message": self.__certificate_created}

    def __to_get_info_list(self, participant_db: type(Participant), certificates: type(Certificate)):
        participant_name = " ".join(
            filter(None, [participant_db.second_name, participant_db.first_name, participant_db.third_name])
        ).strip()

        certificates_schema = [certificate_mapper.to_get_info_schema(certificate_db, participant_name, participant_db.id) for certificate_db in certificates]
        return certificates_schema

    def raise_exception_if_not_found(self, certificate_db: type(Certificate)):
        if not certificate_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__certificate_not_found}
            )
