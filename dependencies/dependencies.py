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


def _extract_token(Authorization: str) -> str | None:
    """Токен из значения cookie «Bearer <jwt>».

    Пустое или битое значение («Bearer», «xyz» без схемы) не должно
    ронять запрос с 500 — возвращаем None, вызывающий код отдаёт 401.
    """
    parts = Authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer" or not parts[1]:
        return None
    return parts[1]


def authorized_only(Authorization: Annotated[str | None, Cookie()] = None):
    if not Authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail={"error": "logged out"}
        )
    token = _extract_token(Authorization)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail={"error": "logged out"}
        )
    return token


def optional_token(Authorization: Annotated[str | None, Cookie()] = None):
    """Токен из cookie, если пользователь авторизован, иначе None (публичные роуты)."""
    if not Authorization:
        return None
    return _extract_token(Authorization)
