from pydantic import BaseModel, EmailStr


class UserLoginSchema(BaseModel):
    email: EmailStr
    password: str
    # Токен Yandex SmartCaptcha (проверяется на сервере, см. utils/captcha.py)
    captcha_token: str | None = None
