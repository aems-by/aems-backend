from pydantic import BaseModel

from db.schemas.equipment.equipment_update import EquipmentUpdateSchema
from db.schemas.nomination_event.nomination_event import NominationEventSchema
from db.schemas.software.software_update import SoftwareUpdateSchema


class UpdateTeamParticipantNominationEventSchema(BaseModel):
    event_id: int
    nomination_id: int | None = None
    new_nomination_id: int | None = None
    team_id: int
    participant_id: int
    supervisor_first_name: str | None = None
    supervisor_second_name: str | None = None
    supervisor_third_name: str | None = None
    educational_institution: str | None = None
    additional_educational_institution: str | None = None

    def to_nomination_event_schema(self):
        return NominationEventSchema(
            event_id=self.event_id,
            nomination_id=self.nomination_id,
            type=self.nomination_event_type,
        )
