import re
from typing import Annotated, Literal, Union

from pydantic import BaseModel, Field, field_validator

# допустимые бейджи (те же, что у участников)
ALLOWED_BADGES = (
    "bug",
    "team",
    "code",
    "heart",
    "security",
    "lead",
    "trophy",
    "star",
    "meh",
)


def _validate_badges(value: list[str] | None) -> list[str] | None:
    if value is None:
        return value
    invalid = [badge for badge in value if badge not in ALLOWED_BADGES]
    if invalid:
        raise ValueError(f"badges must be a subset of {ALLOWED_BADGES}")
    # без дублей, порядок сохраняется
    return list(dict.fromkeys(value))


def _validate_slug(value: str) -> str:
    # латиница, цифры, дефис и подчёркивание; 2–40 символов
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,39}", value or ""):
        raise ValueError(
            "slug must be 2-40 chars: lowercase latin letters, "
            "digits, '-' or '_'"
        )
    return value


def _validate_image_path(value: str | None) -> str | None:
    # фото хранятся только внутри static/images/ (шапка профиля —
    # в public_profiles/{id}/, мигрированное фото участника — в корне);
    # «..» запрещён, чтобы исключить выход за пределы папки
    if value and (
        not value.startswith("static/images/") or ".." in value
    ):
        raise ValueError("photo must be inside static/images/")
    return value


class ProfileMetricSchema(BaseModel):
    """Одна строка блока «Ключевые показатели»."""

    label: str
    value: str

    class Config:
        from_attributes = True


class ProfileAchievementSchema(BaseModel):
    """Одно достижение в блоке «Достижения»."""

    title: str
    description: str = ""
    year: str = ""

    class Config:
        from_attributes = True


# ── контент-блоки публичного профиля ─────────────────────────

class ProfileYandexMusicBlock(BaseModel):
    """Блок «Яндекс Музыка»: текущий трек с обложкой и автором.

    Токен в блоке не хранится — content публичный, а токен живёт в
    отдельной таблице yandex_music_tokens и на страницу не попадает.
    """

    type: Literal["yandex_music"]
    title: str = ""


class ProfileTextBlock(BaseModel):
    """Текстовый блок: заголовок + абзацы."""

    type: Literal["text"]
    title: str = ""
    body: str = ""


class ProfileMetricsBlock(BaseModel):
    """Блок «Ключевые показатели»: пары «показатель — значение»."""

    type: Literal["metrics"]
    title: str = ""
    items: list[ProfileMetricSchema] = []


class ProfileTableBlock(BaseModel):
    """Блок «Таблица»: редактируемые столбцы и строки."""

    type: Literal["table"]
    title: str = ""
    columns: list[str] = []
    rows: list[list[str]] = []

    @field_validator("columns")
    def limit_columns(cls, value: list[str]) -> list[str]:
        if len(value) > 30:
            raise ValueError("table: max 30 columns")
        return value

    @field_validator("rows")
    def limit_rows(cls, value: list[list[str]]) -> list[list[str]]:
        if len(value) > 200:
            raise ValueError("table: max 200 rows")
        return value


class ProfilePhotosBlock(BaseModel):
    """Блок «Фото»: галерея изображений."""

    type: Literal["photos"]
    title: str = ""
    images: list[str] = []

    @field_validator("images")
    def limit_images(cls, value: list[str]) -> list[str]:
        if len(value) > 50:
            raise ValueError("photos: max 50 images")
        return [ _validate_image_path(path) or "" for path in value ]


class ProfileAchievementsBlock(BaseModel):
    """Блок «Достижения»: список с названием, описанием и годом."""

    type: Literal["achievements"]
    title: str = ""
    items: list[ProfileAchievementSchema] = []


ProfileBlockSchema = Annotated[
    Union[
        ProfileTextBlock,
        ProfileMetricsBlock,
        ProfileTableBlock,
        ProfilePhotosBlock,
        ProfileAchievementsBlock,
        ProfileYandexMusicBlock,
    ],
    Field(discriminator="type"),
]


class PublicProfileBaseSchema(BaseModel):
    slug: str
    name: str
    photo_path: str | None = None
    badges: list[str] = []
    content: list[ProfileBlockSchema] = []
    is_published: bool = True

    @field_validator("slug")
    def validate_slug(cls, value: str) -> str:
        return _validate_slug(value)

    @field_validator("name")
    def validate_name(cls, value: str) -> str:
        value = (value or "").strip()
        if not value:
            raise ValueError("name is required")
        if len(value) > 200:
            raise ValueError("name must be at most 200 chars")
        return value

    @field_validator("badges")
    def validate_badges(cls, value: list[str]) -> list[str]:
        return _validate_badges(value) or []

    @field_validator("photo_path")
    def validate_photo(cls, value: str | None) -> str | None:
        return _validate_image_path(value)

    @field_validator("content")
    def limit_blocks(cls, value: list) -> list:
        if len(value) > 100:
            raise ValueError("content: max 100 blocks")
        return value


class PublicProfileCreateSchema(PublicProfileBaseSchema):
    pass


class PublicProfileUpdateSchema(BaseModel):
    id: int

    slug: str | None = None
    name: str | None = None
    photo_path: str | None = None
    badges: list[str] | None = None
    content: list[ProfileBlockSchema] | None = None
    is_published: bool | None = None

    @field_validator("slug")
    def validate_slug(cls, value: str | None) -> str | None:
        if value is None:
            return value
        return _validate_slug(value)

    @field_validator("name")
    def validate_name(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("name is required")
        if len(value) > 200:
            raise ValueError("name must be at most 200 chars")
        return value

    @field_validator("badges")
    def validate_badges(cls, value: list[str] | None) -> list[str] | None:
        return _validate_badges(value)

    @field_validator("photo_path")
    def validate_photo(cls, value: str | None) -> str | None:
        return _validate_image_path(value)

    @field_validator("content")
    def limit_blocks(cls, value: list | None) -> list | None:
        if value is not None and len(value) > 100:
            raise ValueError("content: max 100 blocks")
        return value


class PublicProfileGetSchema(PublicProfileBaseSchema):
    id: int
    creator_id: int | None = None

    class Config:
        from_attributes = True
