from pydantic import BaseModel

from db.schemas.nomination_event.append_nomination_event import (
    AppendNominationEventSchema,
)


class AppendNominationEventGroupSchema(
    BaseModel
):  # todo, not implemented due to lack og information about it
    append_nomination_event_data: AppendNominationEventSchema
