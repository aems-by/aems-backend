from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from starlette.responses import Response

from db.schemas.api_key.api_key import ApiKeySchema
from dependencies.dependencies import authorized_only, get_db
from routes.api_key.api_key_service import ApiKeyService
from urls import URLs

api_key = APIRouter(prefix=URLs.api_key_prefix.value, tags=URLs.api_key_tags.value)


@api_key.get(URLs.get_api_key.value)
async def get_api_key(
    response: Response,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> ApiKeySchema | None:
    return ApiKeyService(db).current(response, token)


@api_key.post(URLs.regenerate_api_key.value)
async def regenerate_api_key(
    response: Response,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
) -> ApiKeySchema:
    return ApiKeyService(db).regenerate(response, token)
