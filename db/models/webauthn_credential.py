from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, LargeBinary, String

from db.database import Base


class WebauthnCredential(Base):
    """Привязанный ключ прохождения аутентификации (WebAuthn/passkey, Face ID)."""

    __tablename__ = "webauthn_credential"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    user_id: int = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    # credential id ключа в base64url — уникален для всего RP
    credential_id: str = Column(String, unique=True, nullable=False)

    # сериализованные данные ключа (AAGUID + credential id + COSE public key)
    public_key: bytes = Column(LargeBinary, nullable=False)

    # счётчик подписей (защита от клонов ключа)
    sign_count: int = Column(Integer, nullable=False, default=0)

    # человекочитаемое имя устройства, например "macOS · Chrome"
    name: str = Column(String, nullable=False, default="")

    created_at: datetime = Column(DateTime, nullable=False, default=datetime.utcnow)
