from fastapi import Cookie, HTTPException
from starlette import status
from typing_extensions import Annotated

from db.database import AsyncSessionLocal


async def get_db():
    async with AsyncSessionLocal() as db:
        yield db


async def authorized_only(Authorization: Annotated[str | None, Cookie()] = None):
    if not Authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail={"error": "logged out"}
        )
    token = Authorization.split()[1]
    return token
