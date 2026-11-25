from fastapi import Cookie, HTTPException
from starlette import status
from typing_extensions import Annotated

from db.database import SessionLocal


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def authorized_only(Authorization: Annotated[str | None, Cookie()] = None):
    if not Authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail={"error": "logged out"}
        )
    token = Authorization.split()[1]
    return token


def optional_token(Authorization: Annotated[str | None, Cookie()] = None):
    """Токен из cookie, если пользователь авторизован, иначе None (публичные роуты)."""
    if not Authorization:
        return None
    return Authorization.split()[1]
