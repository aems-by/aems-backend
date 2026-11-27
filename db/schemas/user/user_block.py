from pydantic import BaseModel


class UserBlockReauthSchema(BaseModel):
    """Повторная аутентификация админа перед блокировкой/разблокировкой.

    type: "password" — пароль админа (зашифрованный публичным ключом,
          как при входе), либо "webauthn" — ответ аутентификатора
          (сначала клиент запрашивает challenge через login/options).
    """

    type: str = "password"
    password: str = ""
    response: dict | None = None


class UserBlockSchema(BaseModel):
    """Блокировка пользователя администратором."""

    user_id: int
    # причина: свой текст либо основание из правил платформы
    reason: str = ""
    reauth: UserBlockReauthSchema


class UserUnblockSchema(BaseModel):
    """Разблокировка пользователя администратором."""

    user_id: int
    reauth: UserBlockReauthSchema
