from db.models.team_participant_nomination_event import TeamParticipantNominationEvent
from fastapi import HTTPException
from sqlalchemy.orm import Session
from starlette import status

from db.crud.team_nomination_event.team_nomination_event import (
    get_nomination_event_team_by_name_db,
)
from db.crud.team_participant_nomination_event.team_participant_nomination_event import (
    append_team_participant_nomination_event_db,
    get_participants_in_nomination_event,
    get_team_participant_by_id_and_nomination_event_db,
    get_team_participant_nomination_event_db,
    update_team_participant_nomination_event_db,
    delete_team_participant_nomination_event_db,
    refresh_db,
    append_db,
)
from db.models.nomination_event import NominationEvent
from db.models.participant import Participant
from db.models.team import Team
from db.models.user import User
from db.schemas.team_nomination_event.append_team_participant_nomination_event import (
    AppendTeamParticipantNominationEventSchema,
)
from db.schemas.team_nomination_event.update_team_participant_nomination_event import (
    UpdateTeamParticipantNominationEventSchema,
)
from db.schemas.team_participant_nomination_event.append_teams_participants_nomination_event import (
    TeamParticipantNominationEventAppendSchema,
)
from db.schemas.team_participant_nomination_event.team_participant_nomination_event import \
    TeamParticipantNominationEventGetSchema
from db.schemas.user.user_role import UserRole
from managers.nomination_event import NominationEventManager
from managers.participant import ParticipantManager
from managers.team import TeamManager
from managers.team_participant import TeamParticipantManager


class TeamParticipantNominationEventManager:
    __db: Session

    def __init__(self, db: Session):
        self.__db = db

        self.__participant_manager = ParticipantManager(db)
        self.__team_manager = TeamManager(db)
        self.__team_participant_manager = TeamParticipantManager(db)
        self.__nomination_event_manger = NominationEventManager(db)

        self.__team_present_more_then_one_time = "team present more then one time"
        self.__participant_present_more_then_one_time = (
            "participant present more then one time"
        )
        self.__user_is_not_creator_or_judge = "user is not participant creator or team creator or judge"
        self.__team_name_already_in_the_event = "team name already in nomination event"
        self.__team_participant_nomination_event_not_found = "team participant not found in nomination event"

    def get_team_participant_nomination_event(
        self,
        nomination_event_db: type(NominationEvent)
    ) -> list[TeamParticipantNominationEventGetSchema]:
        return get_team_participant_nomination_event_db(
            self.__db, nomination_event_db
        )

    def get_team_participant_by_id_and_nomination_event_or_raise_if_not_found(
        self, 
        nomination_event_db: type(NominationEvent),
        participant_db: type(Participant)
    ) -> TeamParticipantNominationEvent:
        tpne_db = get_team_participant_by_id_and_nomination_event_db(
            self.__db, nomination_event_db, participant_db
        )
        self.raise_exception_if_team_participant_not_in_nomination_event(tpne_db)
        return tpne_db

    def get_team_participants_with_participants_in_nomination_event(
        self,
        nomination_event_db: type(NominationEvent)
    ):
        tpne_db = get_participants_in_nomination_event(
            self.__db, nomination_event_db
        )
        self.raise_exception_if_team_participant_not_in_nomination_event(tpne_db)
        return tpne_db

    def append_team_participant_nomination_event(
        self,
        nomination_event_db: type(NominationEvent),
        participant_db: type(Participant),
        team_db: type(Participant),
        team_participant_nomination_event: AppendTeamParticipantNominationEventSchema,
    ):
        append_team_participant_nomination_event_db(
            self.__db,
            nomination_event_db,
            team_db,
            participant_db,
            team_participant_nomination_event,
        )

    def update_team_participant_nomination_event(
        self,
        nomination_event_db: type(NominationEvent),
        participant_db: type(Participant),
        team_participant_nomination_event: UpdateTeamParticipantNominationEventSchema,
    ):
        update_team_participant_nomination_event_db(
            self.__db,
            nomination_event_db,
            participant_db,
            team_participant_nomination_event,
        )

    def delete_team_participant_nomination_event(
        self,
        nomination_event_db: type(NominationEvent),
        participant_db: type(Participant),
    ):
        delete_team_participant_nomination_event_db(
            self.__db, nomination_event_db, participant_db
        )

    def refresh(
        self,
        team_participant_nomination_event: TeamParticipantNominationEventAppendSchema,
        nomination_event_db: NominationEvent,
    ):
        refresh_db(self.__db, nomination_event_db, team_participant_nomination_event)

    def append(
        self,
        team_participant_nomination_event: TeamParticipantNominationEventAppendSchema,
        nomination_event_db: NominationEvent,
    ):
        append_db(self.__db, nomination_event_db, team_participant_nomination_event)

    def validate_received_schema(  # todo extract to validator, (review task)
        self,
        team_participant_nomination_event: TeamParticipantNominationEventAppendSchema,
        nomination_event_db: NominationEvent,
        user_db: User,
    ):
        participant_ids = [
            tp.participant_id
            for tp in team_participant_nomination_event.team_participants
        ]

        team_db = self.__team_manager.get_by_id(
            team_participant_nomination_event.team_id
        )
        self.__team_manager.raise_exception_if_not_found(team_db)
        self.raise_exception_if_team_name_in_event(nomination_event_db, team_db)

        self.raise_exception_if_participant_present_more_then_one_time(participant_ids)

        for tp in team_participant_nomination_event.team_participants:
            participant_db = self.__participant_manager.get_by_id(tp.participant_id)
            self.__participant_manager.raise_exception_if_not_found(participant_db)
            
            self.__team_participant_manager.raise_exception_if_participant_not_in_team(
                participant_db, team_db
            )
            self.__nomination_event_manger.raise_exception_if_participant_in_nomination_event(
                team_db, participant_db, nomination_event_db
            )

    def raise_exception_if_participant_present_more_then_one_time(
        self, participant_ids: list[int]
    ):
        if len(participant_ids) != len(set(participant_ids)):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__participant_present_more_then_one_time},
            )

    def raise_exception_if_user_not_owner_or_judge(
        self, 
        user: type(User), 
        participant: type(Participant), 
        nomination_event: type(NominationEvent), 
        team: type(Team),
        foreign_access: bool = False
    ):
        # foreign_access — администратор с адреса полного доступа
        if participant.creator_id != user.id \
                and team.creator_id != user.id \
                and user not in nomination_event.judges \
                and not foreign_access:

            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": self.__user_is_not_creator_or_judge},
            )

    def raise_exception_if_team_name_in_event(
        self, nomination_event: NominationEvent, team_db: Team
    ):
        nomination_team = get_nomination_event_team_by_name_db(
            self.__db, nomination_event, team_db.name
        )

        if nomination_team and nomination_team.id != team_db.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": self.__team_name_already_in_the_event},
            )

    def raise_exception_if_team_participant_not_in_nomination_event(
        self,
        tpne_db: type(TeamParticipantNominationEvent)
    ):
        if tpne_db is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": self.__team_participant_nomination_event_not_found}
            )