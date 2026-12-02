from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String

from db.database import Base


class YandexMusicToken(Base):
    """OAuth-токен Яндекс Музыки для блока «Яндекс Музыка» в профиле.

    Токен хранится только на сервере и никогда не отдаётся наружу:
    публичная страница получает лишь данные текущего трека (см.
    routes/public_profile/yandex_music.py). Один токен на профиль.
    """

    __tablename__ = "yandex_music_tokens"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    profile_id: int = Column(
        Integer,
        ForeignKey("public_profile.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    token: str = Column(String, nullable=False)

    updated_at: datetime = Column(
        DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow
    )
