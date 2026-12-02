from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String

from db.database import Base


class ApiKey(Base):
    """Персональный API-ключ пользователя.

    Даёт доступ к открытым API (заголовок ``X-API-Key``) и нужен для
    подписки на вебхуки. Один ключ на пользователя: перевыпуск удаляет
    старый и выпускает новый (старый перестаёт работать сразу).
    """

    __tablename__ = "api_keys"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    user_id: int = Column(
        Integer, ForeignKey("users.id"), nullable=False, unique=True, index=True
    )

    # SHA-256-хэш ключа (открытым текстом в БД не хранится — см.
    # ApiKeyManager.hash_key): значение показывается владельцу только
    # один раз, при выпуске/перевыпуске
    api_key: str = Column(String, unique=True, nullable=False, index=True)

    created_at: datetime = Column(
        DateTime, nullable=False, default=datetime.utcnow
    )

    last_used_at: datetime = Column(DateTime, nullable=True)
