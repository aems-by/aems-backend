from pydantic import BaseModel, EmailStr


class UserLoginSchema(BaseModel):
    email: EmailStr
    password: str
    # Токен Cloudflare Turnstile (проверяется на сервере, см. utils/captcha.py)
    captcha_token: str | None = None
