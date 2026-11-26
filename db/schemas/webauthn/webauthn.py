from pydantic import BaseModel


class WebauthnRegisterOptionsSchema(BaseModel):
    """Шаг 1 добавления ключа: сервер готовит challenge."""


class WebauthnRegisterVerifySchema(BaseModel):
    """Шаг 2 добавления ключа: ответ аутентификатора от браузера."""

    # данные из navigator.credentials.create() (id, rawId, type, response)
    response: dict
    # человекочитаемое имя устройства, например "iPhone · Safari"
    name: str = ""


class WebauthnLoginOptionsSchema(BaseModel):
    """Шаг 1 входа по ключу.

    Email необязателен: без почты сервер отдаёт challenge без
    allowCredentials (usernameless-вход — браузер сам покажет
    все привязанные к домену ключи устройства).
    """

    email: str = ""


class WebauthnLoginVerifySchema(BaseModel):
    """Шаг 2 входа по ключу: ответ аутентификатора от браузера."""

    # данные из navigator.credentials.get() (id, rawId, type, response)
    response: dict
    # почта, для которой запрашивались options; пусто при входе без почты —
    # тогда пользователь определяется по credential_id из ответа
    email: str = ""


class WebauthnCredentialDeleteSchema(BaseModel):
    """Удаление привязанного ключа из настроек аккаунта."""

    credential_id: str
