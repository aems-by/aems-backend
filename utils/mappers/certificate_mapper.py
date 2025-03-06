from datetime import datetime
from db.models.certifiacte import Certificate
from db.models.event import Event
from db.models.participant import Participant
from db.schemas.certificate.get_certificate_info import GetCertificateInfoSchema
from dateutil.parser import isoparse

from managers.participant import ParticipantManager


def to_model(event_db: type(Event), nomination_name: str, educational_institution: str, participant_id: int):
    event_start_holding_date = isoparse(event_db.holding_start_date)
    event_end_holding_date = (
        None if 
        not event_db.holding_finish_date 
        or event_start_holding_date.date() == isoparse(event_db.holding_finish_date).date()
        else isoparse(event_db.holding_finish_date).date()
    )    
    certificate = Certificate(
        event_name = event_db.name,
        event_start_date = event_start_holding_date,
        event_end_date = event_end_holding_date,
        nomination_name = nomination_name,
        participant_educational_institution = educational_institution,
        participant_id = participant_id,
        organizers = event_db.organizers
    )
    return certificate


def to_get_info_schema(certificate_db: type(Certificate), participant_name: str, participant_id: int):
    organizers = [org.name for org in certificate_db.organizers]

    return GetCertificateInfoSchema(
        id = certificate_db.id,
        event_name = certificate_db.event_name,
        nomination_name = certificate_db.nomination_name,
        event_start_date = certificate_db.event_start_date.date(),
        event_end_date = certificate_db.event_end_date.date() if certificate_db.event_end_date else None,
        participant_name = participant_name,
        participant_id = participant_id,
        participant_educational_institution = certificate_db.participant_educational_institution,
        organizers = organizers
    )
