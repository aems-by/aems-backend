from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, JSON
from sqlalchemy.orm import relationship

from db.database import Base


class PublicProfile(Base):
    """Публичный профиль: aems.by/{slug}.

    Отдельная сущность (не привязана к участнику): администратор
    с адресом полного доступа создаёт страницу с нуля — шапка
    (имя, фото, бейджи) и контент-блоки (текст, показатели,
    таблицы, фото, достижения).
    """

    __tablename__ = "public_profile"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    # адрес профиля, например dev-портала: aems.by/dev-portal
    slug: str = Column(String, unique=True, nullable=False, index=True)

    # имя в шапке профиля
    name: str = Column(String, nullable=False)

    # фото шапки (путь вида static/images/public_profiles/{id}/...)
    photo_path: str = Column(String, nullable=True)

    # бейджи шапки: список из bug | team | code | heart
    badges: list = Column(JSON, nullable=False, server_default="[]")

    # контент-блоки страницы, порядок = порядок рендера:
    # [{ "type": "text" | "metrics" | "table" | "photos" | "achievements", ... }]
    content: list = Column(JSON, nullable=False, server_default="[]")

    is_published: bool = Column(Boolean, nullable=False, server_default="true")

    creator_id: int = Column(Integer, ForeignKey("users.id"), nullable=False)

    creator = relationship("User")
