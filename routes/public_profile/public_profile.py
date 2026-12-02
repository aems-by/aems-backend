import os
import shutil

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    HTTPException,
    Request,
    Response,
    UploadFile,
)
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from starlette import status
from yandex_music.exceptions import UnauthorizedError

from db.crud.public_profile.public_profile import (
    create_public_profile_db,
    delete_public_profile_db,
    get_public_profile_by_id_db,
    get_public_profile_by_slug_db,
    get_public_profiles_db,
    update_public_profile_db,
)
from db.models.public_profile import PublicProfile
from db.models.yandex_music import YandexMusicToken
from db.schemas.file_params.file_extensions import FileExtensions
from db.schemas.file_params.file_size_limits import FileSizeLimitBytes
from db.schemas.public_profile.public_profile import (
    PublicProfileCreateSchema,
    PublicProfileGetSchema,
    PublicProfileUpdateSchema,
)
from db.schemas.public_profile.yandex_music import (
    YandexMusicStatusSchema,
    YandexMusicTokenSchema,
    YandexMusicTrackSchema,
)
from db.schemas.token.token_decoded import TokenDecodedSchema
from dependencies.dependencies import get_db, authorized_only
from managers.file_manager import FileManager
from managers.token import TokenManager
from urls import URLs
from utils import yandex_music as ym
from utils.ip_access import is_admin_full_access_ip
from utils.rate_limit import make_rate_limit

public_profiles = APIRouter(
    prefix=URLs.public_profile_prefix.value, tags=URLs.public_profile_tags.value
)

# папка с фото публичных профилей (отдаётся nginx/starlette как /static/images)
PROFILE_IMAGES_ROOT = "static/images/public_profiles"


def _decode_token(token: str, response: Response, db: Session) -> TokenDecodedSchema:
    return TokenManager(db).decode_token(token, response)


def _require_full_access(
    request: Request, token: str, response: Response, db: Session
) -> TokenDecodedSchema:
    """Только администратор с адреса полного доступа (201.58.181.127).

    Управление публичными профилями недоступно остальным —
    в том числе администраторам с другого адреса.
    """
    decoded = _decode_token(token, response, db)
    if decoded.role != "admin" or not is_admin_full_access_ip(request):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"error": "full access ip required"},
        )
    return decoded


def _profile_folder(profile_id: int) -> str:
    return f"{PROFILE_IMAGES_ROOT}/{profile_id}"


def _collect_referenced_images(profile_db) -> set[str]:
    """Все пути фото, на которые ссылается профиль (шапка + галереи)."""
    referenced: set[str] = set()
    if profile_db.photo_path:
        referenced.add(profile_db.photo_path)
    for block in profile_db.content or []:
        if isinstance(block, dict) and block.get("type") == "photos":
            referenced.update(path for path in (block.get("images") or []) if path)
    return referenced


def _cleanup_unused_images(
    profile_id: int, referenced: set[str], background_tasks: BackgroundTasks
) -> None:
    """Удаляет файлы из папки профиля, на которые больше не ссылаются."""
    folder = _profile_folder(profile_id)
    if not os.path.isdir(folder):
        return
    for entry in os.scandir(folder):
        if entry.is_file() and f"{folder}/{entry.name}" not in referenced:
            background_tasks.add_task(os.remove, entry.path)


def _delete_profile_folder(
    profile_id: int, background_tasks: BackgroundTasks
) -> None:
    background_tasks.add_task(
        shutil.rmtree, _profile_folder(profile_id), ignore_errors=True
    )


@public_profiles.post(URLs.public_profile.value)
def create_public_profile(
    request: Request,
    response: Response,
    profile: PublicProfileCreateSchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    decoded = _require_full_access(request, token, response, db)

    if get_public_profile_by_slug_db(db, profile.slug):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": "slug already taken"},
        )

    profile_db = create_public_profile_db(db, profile, decoded.user_id)
    return PublicProfileGetSchema.model_validate(profile_db)


@public_profiles.get(URLs.public_profile.value)
def list_public_profiles(
    request: Request,
    response: Response,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    """Список всех публичных профилей (только полный доступ)."""
    _require_full_access(request, token, response, db)
    return [
        PublicProfileGetSchema.model_validate(item)
        for item in get_public_profiles_db(db)
    ]


@public_profiles.get(URLs.public_profile_item.value)
def get_public_profile(
    profile_id: int,
    request: Request,
    response: Response,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    """Один профиль для редактора (только полный доступ)."""
    _require_full_access(request, token, response, db)
    profile_db = get_public_profile_by_id_db(db, profile_id)
    if not profile_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "public profile not found"},
        )
    return PublicProfileGetSchema.model_validate(profile_db)


@public_profiles.patch(URLs.public_profile_update.value)
def update_public_profile(
    profile_id: int,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    profile: PublicProfileUpdateSchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    _require_full_access(request, token, response, db)

    profile_db = get_public_profile_by_id_db(db, profile_id)
    if not profile_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "public profile not found"},
        )

    # смена слага — проверка уникальности среди остальных профилей
    if profile.slug and profile.slug != profile_db.slug:
        existing = get_public_profile_by_slug_db(db, profile.slug)
        if existing and existing.id != profile_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": "slug already taken"},
            )

    profile_db = update_public_profile_db(db, profile_db, profile)

    # фото, на которые профиль больше не ссылается, удаляем
    _cleanup_unused_images(
        profile_id, _collect_referenced_images(profile_db), background_tasks
    )
    return PublicProfileGetSchema.model_validate(profile_db)


@public_profiles.delete(URLs.public_profile_delete.value)
def delete_public_profile(
    profile_id: int,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    _require_full_access(request, token, response, db)

    profile_db = get_public_profile_by_id_db(db, profile_id)
    if not profile_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "public profile not found"},
        )
    delete_public_profile_db(db, profile_db)
    _delete_profile_folder(profile_id, background_tasks)
    return {"message": "public profile deleted"}


@public_profiles.post(URLs.public_profile_photos.value)
async def upload_public_profile_photos(
    profile_id: int,
    request: Request,
    response: Response,
    background_tasks: BackgroundTasks,
    files: list[UploadFile] = File(...),
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    """Загрузка фото профиля (шапка/галерея) — возвращает пути."""
    _require_full_access(request, token, response, db)

    profile_db = get_public_profile_by_id_db(db, profile_id)
    if not profile_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "public profile not found"},
        )

    folder = _profile_folder(profile_id)
    os.makedirs(folder, exist_ok=True)

    paths = []
    for file in files:
        file_manager = FileManager()
        await file_manager.get_file_info(file)
        file_manager.validate_file_extension(
            file.filename, FileExtensions.IMG.value + ["webp"]
        )
        file_manager.validate_file_size(FileSizeLimitBytes.IMG_limit.value)
        paths.append(file_manager.save_file(folder, background_tasks))

    return {"paths": paths}


@public_profiles.get(URLs.public_profile_by_slug.value)
def get_public_profile_by_slug(
    slug: str,
    db: Session = Depends(get_db),
):
    """Публичный профиль по адресу aems.by/{slug} — без авторизации."""
    profile_db = get_public_profile_by_slug_db(db, slug)
    if not profile_db or not profile_db.is_published:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "public profile not found"},
        )
    return PublicProfileGetSchema.model_validate(profile_db)


# ── блок «Яндекс Музыка» ──────────────────────────────────────
# Токен администратора хранится только в БД (таблица yandex_music_tokens)
# и никогда не отдаётся наружу: публичная страница получает лишь данные
# текущего трека, все обращения к Яндексу — только с нашего сервера.

def _get_yandex_token_db(db: Session, profile_id: int) -> str | None:
    row = (
        db.query(YandexMusicToken)
        .filter(YandexMusicToken.profile_id == profile_id)
        .first()
    )
    return row.token if row else None


def _require_published_profile(db: Session, profile_id: int) -> None:
    """Публичные данные (трек/обложка) — только для опубликованного профиля."""
    profile_db = get_public_profile_by_id_db(db, profile_id)
    if not profile_db or not profile_db.is_published:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "public profile not found"},
        )


@public_profiles.put(URLs.public_profile_yandex_token.value)
def set_yandex_music_token(
    profile_id: int,
    request: Request,
    response: Response,
    payload: YandexMusicTokenSchema,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    """Сохранение токена Яндекс Музыки (только полный доступ).

    Токен проверяется на месте: неверный — 400, Яндекс недоступен — 503.
    """
    _require_full_access(request, token, response, db)

    profile_db = get_public_profile_by_id_db(db, profile_id)
    if not profile_db:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "public profile not found"},
        )

    token_value = payload.token.strip()
    try:
        ym.validate_token(token_value)
    except UnauthorizedError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "yandex token invalid"},
        )
    except Exception:  # noqa: BLE001 — Яндекс недоступен, не вина токена
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"error": "yandex unavailable"},
        )

    row = (
        db.query(YandexMusicToken)
        .filter(YandexMusicToken.profile_id == profile_id)
        .first()
    )
    if row:
        row.token = token_value
    else:
        db.add(YandexMusicToken(profile_id=profile_id, token=token_value))
    db.commit()
    ym.invalidate_track_cache(profile_id)
    return YandexMusicStatusSchema(has_token=True)


@public_profiles.get(URLs.public_profile_yandex_token.value)
def get_yandex_music_token(
    profile_id: int,
    request: Request,
    response: Response,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    """Статус токена для редактора: сам токен наружу не отдаётся."""
    _require_full_access(request, token, response, db)
    if not get_public_profile_by_id_db(db, profile_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "public profile not found"},
        )
    return YandexMusicStatusSchema(
        has_token=_get_yandex_token_db(db, profile_id) is not None
    )


@public_profiles.delete(URLs.public_profile_yandex_token.value)
def delete_yandex_music_token(
    profile_id: int,
    request: Request,
    response: Response,
    token: str = Depends(authorized_only),
    db: Session = Depends(get_db),
):
    """Удаление токена (блок перестаёт показывать трек)."""
    _require_full_access(request, token, response, db)
    db.query(YandexMusicToken).filter(
        YandexMusicToken.profile_id == profile_id
    ).delete()
    db.commit()
    ym.invalidate_track_cache(profile_id)
    return YandexMusicStatusSchema(has_token=False)


@public_profiles.get(
    URLs.public_profile_yandex_track.value,
    dependencies=[Depends(make_rate_limit("ym_track", 30, 10))],
)
def get_yandex_music_track(
    profile_id: int,
    db: Session = Depends(get_db),
):
    """Текущий трек для публичной страницы — без авторизации."""
    _require_published_profile(db, profile_id)

    token_value = _get_yandex_token_db(db, profile_id)
    if not token_value:
        return YandexMusicTrackSchema(available=False, reason="no_token")

    data = ym.get_track(profile_id, token_value)
    public = {key: value for key, value in data.items() if key != "_cover_url"}
    return YandexMusicTrackSchema.model_validate(public)


@public_profiles.get(
    URLs.public_profile_yandex_cover.value,
    dependencies=[Depends(make_rate_limit("ym_cover", 30, 10))],
)
def get_yandex_music_cover(
    profile_id: int,
    db: Session = Depends(get_db),
):
    """Прокси обложки: браузер забирает её у нас, не у Яндекса."""
    _require_published_profile(db, profile_id)

    token_value = _get_yandex_token_db(db, profile_id)
    if not token_value:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "cover not found"},
        )

    cover_url = ym.get_track(profile_id, token_value).get("_cover_url")
    if not cover_url:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "cover not found"},
        )

    result = ym.fetch_cover(cover_url)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "cover not found"},
        )
    content, content_type = result

    # кусками по 64 КБ: иначе журнал запросов запишет картинку целиком
    def _chunks():
        for offset in range(0, len(content), 65536):
            yield content[offset : offset + 65536]

    return StreamingResponse(
        _chunks(),
        media_type=content_type,
        headers={"Cache-Control": "public, max-age=3600"},
    )
