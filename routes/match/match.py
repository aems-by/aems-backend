from fastapi import APIRouter, Depends
from starlette.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from db.schemas.match.set_bracket_match_result_schema import SetBracketMatchResultSchema
from db.schemas.match.set_group_match_result_schema import SetGroupMatchResultSchema
from db.schemas.match.set_swiss_match_result_schema import SetSwissMatchResultSchema
from db.schemas.nomination_event.group_nomination_event import GroupNominationEventSchema
from db.schemas.nomination_event.nomination_event import NominationEventSchema
from db.schemas.nomination_event.olympyc_nomination_event import (
    OlympicNominationEventSchema,
)
from db.schemas.nomination_event.swiss_nomination_event import SwissNominationEventSchema
from dependencies.dependencies import authorized_only, get_db
from routes.match.match_service import MatchService
from urls import URLs

match = APIRouter(prefix=URLs.match_prefix.value, tags=URLs.match_tags.value)


@match.get(URLs.get_group_matches.value)
async def get_group_matches_of_tournament(
    nomination_event: NominationEventSchema = Depends(),
    db: AsyncSession = Depends(get_db),
):
    service = MatchService(db)
    return await service.get_group_matches(nomination_event)


@match.get(URLs.get_bracket_matches.value)
async def get_bracket_matches_of_tournament(
    nomination_event: OlympicNominationEventSchema = Depends(),
    db: AsyncSession = Depends(get_db),
):
    service = MatchService(db)
    return await service.get_bracket_matches(nomination_event)


@match.get(URLs.get_swiss_matches.value)
async def get_swiss_matches_of_tournament(
    nomination_event: SwissNominationEventSchema = Depends(),
    db: AsyncSession = Depends(get_db),
):
    service = MatchService(db)
    return await service.get_swiss_matches(nomination_event)


@match.post(URLs.set_group_match_result.value)
async def set_group_match_result(
    response: Response,
    data: SetGroupMatchResultSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = MatchService(db)
    return await service.set_group_match_result(response, token, data)


@match.post(URLs.set_group_match_result_in_bulk.value)
async def set_group_match_result_in_bulk(
    response: Response,
    data: list[SetGroupMatchResultSchema],
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = MatchService(db)
    return await service.set_group_match_result_in_bulk(response, token, data)


@match.post(URLs.set_swiss_match_result.value)
async def set_swiss_match_result(
    response: Response,
    data: SetSwissMatchResultSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = MatchService(db)
    return await service.set_swiss_match_result(response, token, data)


@match.post(URLs.set_swiss_match_result_in_bulk.value)
async def set_swiss_match_result_in_bulk(
    response: Response,
    data: list[SetSwissMatchResultSchema],
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = MatchService(db)
    return await service.set_swiss_match_result_in_bulk(response, token, data)


@match.post(URLs.set_bracket_match_result.value)
async def set_bracket_match_result(
    response: Response,
    data: SetBracketMatchResultSchema,
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = MatchService(db)
    return await service.set_bracket_match_result(response, token, data)


@match.post(URLs.set_bracket_match_result_in_bulk.value)
async def set_bracket_match_result_in_bulk(
    response: Response,
    data: list[SetBracketMatchResultSchema],
    token: str = Depends(authorized_only),
    db: AsyncSession = Depends(get_db),
):
    service = MatchService(db)
    return await service.set_bracket_match_result_in_bulk(response, token, data)


@match.get(URLs.get_tournament_status.value)
async def get_tournament_status(
    nomination_event: OlympicNominationEventSchema = Depends(),
    db: AsyncSession = Depends(get_db),
):
    service = MatchService(db)
    return await service.get_tournament_status(nomination_event)


@match.get(URLs.get_playoff_results.value)
async def get_playoff_results(
    nomination_event: OlympicNominationEventSchema = Depends(),
    db: AsyncSession = Depends(get_db),
):
    service = MatchService(db)
    return await service.get_playoff_results(nomination_event)


@match.get(URLs.get_swiss_results.value)
async def get_swiss_results(
    nomination_event: SwissNominationEventSchema = Depends(),
    db: AsyncSession = Depends(get_db),
):
    service = MatchService(db)
    return await service.get_swiss_results(nomination_event)


@match.get(URLs.get_group_results.value)
async def get_group_results(
    nomination_event: GroupNominationEventSchema = Depends(),
    db: AsyncSession = Depends(get_db),
):
    service = MatchService(db)
    return await service.get_group_results(nomination_event)
