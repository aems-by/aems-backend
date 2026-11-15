from pydantic import BaseModel

from db.schemas.equipment.equipment_create import EquipmentCreateSchema
from db.schemas.software.software_create import SoftwareCreateSchema


class TeamParticipantAppendSchema(BaseModel):
    participant_id: int
    softwares: list[SoftwareCreateSchema] | None
    equipments: list[EquipmentCreateSchema] | None

    educational_institution: str
    additional_educational_institution: str | None

    supervisor_first_name: str
    supervisor_second_name: str
    supervisor_third_name: str
