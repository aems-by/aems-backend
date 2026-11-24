from pyisemail import is_email
from pydantic import Field, field_validator, model_validator

from db.schemas.user.user import UserSchema
from db.schemas.user.user_role import UserRole


class UserRegisterSchema(UserSchema):
    # Роль задаётся только из белого списка: публичная регистрация не может
    # выдать admin/specialist (обход через произвольную строку закрыт).
    role: UserRole = Field(default=UserRole.judge)
    password: str = Field(min_length=7)

    # Юридические согласия обязательны при регистрации (требования
    # законодательства РБ): обработка персональных данных и
    # пользовательское соглашение.
    personal_data_consent: bool = False
    user_agreement_accepted: bool = False
    # Токен Cloudflare Turnstile (проверяется на сервере, см. utils/captcha.py)
    captcha_token: str | None = None

    @field_validator("email")
    def validate_email(cls, value: str):
        if not is_email(value, check_dns=True):
            raise ValueError(
                "Incorrect email format"
            )
        return value

    @model_validator(mode="after")
    def validate_consents(self):
        if not self.personal_data_consent:
            raise ValueError("personal data consent is required")
        if not self.user_agreement_accepted:
            raise ValueError("user agreement must be accepted")
        return self
