from starlette.responses import Response

from db.models.nomination_event import NominationEvent
from db.models.team_participant import TeamParticipant
from db.schemas.team_nomination_event.update_team_participant_nomination_event import (
    UpdateTeamParticipantNominationEventSchema,
)
from db.schemas.team_participant_nomination_event.append_teams_participants_nomination_event import (
    TeamParticipantNominationEventAppendSchema,
)
from db.schemas.team_participant_nomination_event.team_participant_nomination_event import \
    TeamParticipantNominationEventGetSchema
from managers.event import EventManager
from managers.nomination import NominationManager
from managers.nomination_event import NominationEventManager
from managers.participant import ParticipantManager
from managers.team import TeamManager
from managers.team_participant import TeamParticipantManager
from managers.team_participant_nomination_event import (
    TeamParticipantNominationEventManager,
)
from managers.token import TokenManager
from managers.user import UserManager
from utils.retriever_util import Retriever


class TeamParticipantNominationEventService:
    def __init__(self, db):
        self.__event_manager = EventManager(db)
        self.__token_manager = TokenManager(db)
        self.__team_manager = TeamManager(db)
        self.__nomination_event_manager = NominationEventManager(db)
        self.__nomination_manager = NominationManager(db)
        self.__participant_manager = ParticipantManager(db)
        self.__team_participant_nomination_event_manager = (
            TeamParticipantNominationEventManager(db)
        )
        self.__team_participant_manager = TeamParticipantManager(db)
        self.__user_manager = UserManager(db)

        self.__retriever = Retriever(db)

        self.__team_participant_appended_message = (
            "team participants appended to nomination event"
        )
        self.__team_participant_updated_message = (
            "team participant updated in nomination event"
        )
        self.__team_participant_deleted_message = (
            "team participant deleted from nomination event"
        )

    async def get_team_participant_nomination_event(
            self,
            response: Response,
            token: str,
            event_id: int,
            nomination_id: int
    ) -> list[TeamParticipantNominationEventGetSchema]:
        decoded_token = await self.__token_manager.decode_token(token, response)
        event_db = await self.__event_manager.get_by_id_or_raise_if_not_found(event_id)
        nomination_db = (
            await self.__nomination_manager.get_by_id_or_raise_exception_if_not_found(
                nomination_id
            )
        )

        nomination_event_db = await self.__nomination_event_manager.get_by_event_nomination(
            event_db, nomination_db
        )
        self.__nomination_event_manager.raise_exception_if_not_found(nomination_event_db)

        self.__nomination_event_manager.raise_exception_if_user_not_owner_or_judge(decoded_token.user_id,
                                                                                   nomination_event_db, event_db)

        team_participant_nomination_event = await self.__team_participant_nomination_event_manager.get_team_participant_nomination_event(
            nomination_event_db
        )
        return team_participant_nomination_event

    async def append_team_participant_nomination_event(
        self,
        response: Response,
        token: str,
        team_participant_nomination_event: TeamParticipantNominationEventAppendSchema,
    ):

        event_db = await self.__event_manager.get_by_id_or_raise_if_not_found(
            team_participant_nomination_event.nomination_event.event_id
        )
        nomination_db = await self.__nomination_manager.get_by_id(
            team_participant_nomination_event.nomination_event.nomination_id
        )
        nomination_event_db = (
            await self.__nomination_event_manager.get_nomination_event_or_raise_if_not_found(
                nomination_db,
                event_db,
                team_participant_nomination_event.nomination_event.type,
            )
        )
        self.__nomination_event_manager.raise_exception_if_registration_finished(
            nomination_event_db
        )

        decoded_token = await self.__token_manager.decode_token(token, response)
        user_db = await self.__user_manager.get_user_by_id_or_raise_if_not_found(
            decoded_token.user_id
        )

        await self.__team_participant_nomination_event_manager.validate_received_schema(
            team_participant_nomination_event, nomination_event_db, user_db
        )

        await self.__team_participant_nomination_event_manager.append(
            team_participant_nomination_event, nomination_event_db
        )
        return {"message": self.__team_participant_appended_message}

    async def update_team_participant_nomination_event(
        self,
        response: Response,
        token: str,
        team_participant_nomination_event: UpdateTeamParticipantNominationEventSchema,
    ):
        decoded_token = await self.__token_manager.decode_token(token, response)
        await self.__user_manager.get_user_by_id_or_raise_if_not_found(
            decoded_token.user_id
        )
        event_db = await self.__event_manager.get_by_id_or_raise_if_not_found(
            team_participant_nomination_event.event_id
        )
        nomination_db = (
            await self.__nomination_manager.get_by_id_or_raise_exception_if_not_found(
                team_participant_nomination_event.nomination_id
            )
        )
        nomination_event_db = await self.__nomination_event_manager.get_by_event_nomination(
            event_db, nomination_db
        )
        self.__nomination_event_manager.raise_exception_if_not_found(
            nomination_event_db
        )

        participant_db = await self.__participant_manager.get_by_id_or_raise_if_not_found(
            team_participant_nomination_event.participant_id
        )
        team_db = await self.__team_manager.get_by_id_or_raise_if_not_found(
            team_participant_nomination_event.team_id
        )
        self.__team_manager.raise_exception_if_user_not_owner_or_judge(
            team_db, nomination_event_db, decoded_token.user_id
        )
        
        await self.__nomination_event_manager.raise_exception_if_participant_not_in_nomination_event(
            participant_db.email, nomination_event_db
        )
        self.__nomination_event_manager.raise_exception_if_registration_finished(
            nomination_event_db
        )

        team_participant_db = await self.__team_participant_manager.get_team_participant_of_raise_if_not_found(
            team_db, participant_db
        )

        if team_participant_nomination_event.new_nomination_id is not None:
            new_nomination_db = (
                await self.__nomination_manager.get_by_id_or_raise_exception_if_not_found(
                    team_participant_nomination_event.new_nomination_id
                )
            )
            new_nomination_event_db = (
                await self.__nomination_event_manager.get_by_event_nomination(
                    event_db, new_nomination_db
                )
            )
            self.__nomination_event_manager.raise_exception_if_not_found(
                new_nomination_event_db
            )
            self.__nomination_event_manager.raise_exception_if_registration_finished(
                new_nomination_event_db
            )

        await self.__team_participant_nomination_event_manager.update_team_participant_nomination_event(
            nomination_event_db, team_participant_db, team_participant_nomination_event
        )
        return {"message": self.__team_participant_updated_message}

    async def delete_team_participant_nomination_event(
        self,
        response: Response,
        token: str,
        team_participant: type(TeamParticipant),
        nomination_event: type(NominationEvent),
    ):
        decoded_token, user_db, event_db, nomination_db, nomination_event_db = (
            await self.__retriever.get_decoded_token_user_nomination_event_nomination_event(
                response, token, nomination_event
            )
        )

        participant_db = await self.__participant_manager.get_by_id_or_raise_if_not_found(
            team_participant.participant_id
        )
        team_db = await self.__team_manager.get_by_id_or_raise_if_not_found(
            team_participant.team_id
        )
        self.__team_participant_nomination_event_manager.raise_exception_if_user_not_owner_or_judge(
            user_db, participant_db, nomination_event_db, team_db
        )
        self.__nomination_event_manager.raise_exception_if_tournament_started(
            nomination_event_db
        )
        await self.__nomination_event_manager.raise_exception_if_participant_not_in_nomination_event(
            participant_db.email, nomination_event_db
        )
        await self.__team_participant_nomination_event_manager.delete_team_participant_nomination_event(
            nomination_event_db, participant_db
        )
        return {"message": self.__team_participant_deleted_message}
