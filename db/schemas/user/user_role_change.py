from pydantic import BaseModel


class UserRoleChangeSchema(BaseModel):
    """Смена ранга (роли) пользователя администратором.

    role: admin | judge | specialist (см. db.schemas.user.user_role).
    Подтверждение — на клиенте; роль зашита в JWT, поэтому после смены
    активные сессии пользователя закрываются.
    """

    user_id: int
    role: str
