from datetime import datetime
from db.models.certifiacte import Certificate
from db.models.event import Event


def to_model(event_db: type(Event), nomination_name: str, educational_institution: str, participant_id: int):
    event_start_holding_date = datetime.fromisoformat(event_db.holding_start_date)
    event_end_holding_date = datetime.fromisoformat(event_db.holding_finish_date)
    event_end_holding_date = (
        None 
        if event_start_holding_date.date() == event_end_holding_date.date() 
        else event_end_holding_date.date()
    )
    
    print(f"event start {event_start_holding_date}")
    print(f"event start date {event_start_holding_date.date()}")
    
    certificate = Certificate(
        event_name = event_db.name,
        event_start_date = event_start_holding_date,
        event_end_holding_date = event_end_holding_date,
        nomination_name = nomination_name,
        participant_educational_institution = educational_institution,
        participant_id = participant_id,
        organizers = event_db.organizers
    )
    return certificate
