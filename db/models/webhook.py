from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Boolean

from db.database import Base


class Webhook(Base):
    """Подписка пользователя на события портала (вебхук).

    При наступлении события портлад отправляет POST на ``url`` с подписью
    HMAC-SHA256 в заголовке ``X-AEMS-Signature`` (секрет — ``secret``).
    """

    __tablename__ = "webhooks"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    user_id: int = Column(
        Integer, ForeignKey("users.id"), nullable=False, index=True
    )

    url: str = Column(String, nullable=False)

    # секрет подписи полезной нагрузки (показывается владельцу в настройках)
    secret: str = Column(String, nullable=False)

    # список типов событий в JSON-массиве, например
    # ["registration.created", "registration.status_changed"]
    events: str = Column(String, nullable=False, default="[]")

    is_active: bool = Column(Boolean, nullable=False, default=True)

    created_at: datetime = Column(
        DateTime, nullable=False, default=datetime.utcnow
    )

    # результат последней доставки — чтобы видеть, «жив» ли endpoint
    last_status: int = Column(Integer, nullable=True)
    last_delivered_at: datetime = Column(DateTime, nullable=True)
    last_error: str = Column(String, nullable=True)
