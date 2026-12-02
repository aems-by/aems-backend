from pydantic import BaseModel, Field


class YandexMusicTokenSchema(BaseModel):
    """Тело сохранения токена Яндекс Музыки (только для админа)."""

    token: str = Field(min_length=10, max_length=512)


class YandexMusicStatusSchema(BaseModel):
    """Статус токена для редактора: сам токен наружу не отдаётся."""

    has_token: bool


class YandexMusicTrackSchema(BaseModel):
    """Текущий трек для публичной страницы профиля.

    Данные собирает сервер по своему токену: браузер никогда не
    обращается к API Яндекса напрямую.
    """

    available: bool
    # no_token | nothing_playing | unauthorized | unavailable
    reason: str | None = None
    playing: bool = False
    title: str = ""
    artists: list[str] = []
    has_cover: bool = False
    duration_ms: int = 0
    progress_ms: int = 0
    device: str = ""
    track_url: str = ""
