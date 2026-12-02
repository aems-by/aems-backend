"""Сервис входа и привязки ключа прохождения аутентификации (WebAuthn/passkey).

Ключ (Face ID / Touch ID / Windows Hello / программный ключ) привязывается
в настройках аккаунта и затем используется вместо пароля: браузер отдаёт
подпись, сервер проверяет её публичным ключом и выпускает обычный JWT.

Состояние (challenge) хранится в Redis с TTL (одноразовое, достаётся
и удаляется в одном действии) — общий склад для всех uvicorn-воркеров:
options-запрос и verify могут попасть в разные процессы. При
недоступности Redis — откат в память процесса (вход по ключу может
временно не работать между воркерами, но приложение живёт).
"""

import base64
import json
import logging
import time
from urllib.parse import urlparse

from fastapi import HTTPException
from sqlalchemy.orm import Session
from starlette import status
from starlette.responses import Response

from config import get_settings
from db.crud.webauthn.webauthn_credential import (
    create_credential_db,
    delete_credential_db,
    get_credential_by_credential_id_db,
    get_credentials_by_user_db,
    update_sign_count_db,
)
from db.models.user import User
from db.models.webauthn_credential import WebauthnCredential
from fido2.server import Fido2Server
from fido2.utils import websafe_encode
from fido2.webauthn import (
    AttestedCredentialData,
    PublicKeyCredentialUserEntity,
    ResidentKeyRequirement,
    UserVerificationRequirement,
)
from db.crud.user.user import get_user_by_email_db, get_user_by_id_db
from managers.user import UserManager
from routes.auth.auth_service import AuthService

settings = get_settings()

# RP ID и origin берём из настройки домена: прод — https://aems.by,
# тест-стенд — http://201.58.181.127:3010
_origin = settings.domain_url.rstrip("/")
_rp_id = urlparse(_origin).hostname or "aems.by"

_server = Fido2Server(rp={"id": _rp_id, "name": "AEMS"})

_CHALLENGE_TTL_SECONDS = 300
_CHALLENGE_KEY_PREFIX = "aems:webauthn:challenge:"
_redis_client = None
_redis_broken = False
# fallback: память процесса, когда Redis недоступен
_challenges: dict[str, tuple[dict, float]] = {}

logger = logging.getLogger(__name__)

_MAX_CREDENTIALS_PER_USER = 10

# человекочитаемое имя ключа по умолчанию
_DEFAULT_CREDENTIAL_NAME = "Ключ"


def _get_redis():
    """Ленивое подключение к Redis; None — недоступен."""
    global _redis_client, _redis_broken
    if _redis_broken:
        return None
    if _redis_client is None:
        try:
            import redis as redis_lib

            _redis_client = redis_lib.Redis(
                host="127.0.0.1",
                port=6379,
                db=1,
                socket_timeout=0.2,
                socket_connect_timeout=0.2,
            )
            _redis_client.ping()
        except Exception as exc:  # noqa: BLE001
            logger.warning(
                "webauthn: Redis недоступен (%s), challenge в памяти", exc
            )
            _redis_broken = True
            _redis_client = None
    return _redis_client


def _encode_state(state: dict) -> str:
    """JSON для state от Fido2Server: bytes → base64, enum → имя класса.

    Неизвестные типы не проглатываем (TypeError уводит в fallback
    в памяти), чтобы молча не потерять проверки register_complete.
    """
    import enum

    def _default(obj):
        if isinstance(obj, bytes):
            return {"_b64": base64.b64encode(obj).decode()}
        if isinstance(obj, enum.Enum):
            return {"_enum": [type(obj).__name__, obj.name]}
        raise TypeError(f"state не сериализуется: {type(obj)!r}")

    return json.dumps(state, default=_default)


def _decode_state(raw: str) -> dict:
    from fido2 import webauthn as _fido2_webauthn

    def _object_hook(obj: dict) -> object:
        if set(obj) == {"_b64"}:
            return base64.b64decode(obj["_b64"])
        if set(obj) == {"_enum"}:
            class_name, member = obj["_enum"]
            enum_cls = getattr(_fido2_webauthn, class_name, None)
            if enum_cls is None:
                raise ValueError(f"неизвестный enum {class_name}")
            return enum_cls[member]
        return obj

    return json.loads(raw, object_hook=_object_hook)


def _save_challenge(key: str, state: dict) -> None:
    client = _get_redis()
    if client is not None:
        try:
            client.setex(
                _CHALLENGE_KEY_PREFIX + key, _CHALLENGE_TTL_SECONDS, _encode_state(state)
            )
            return
        except Exception as exc:  # noqa: BLE001
            logger.warning("webauthn: ошибка Redis (%s), challenge в памяти", exc)
    # fallback: чистка протухших + сохранение в памяти процесса
    now = time.monotonic()
    for stale_key, (_, expires_at) in list(_challenges.items()):
        if expires_at <= now:
            _challenges.pop(stale_key, None)
    _challenges[key] = (state, now + _CHALLENGE_TTL_SECONDS)


def _take_challenge(key: str) -> dict:
    """Достаёт и сразу удаляет challenge (защита от повторного использования)."""
    client = _get_redis()
    if client is not None:
        try:
            # GETDEL — атомарное «прочитать и удалить» (Redis >= 6.2)
            raw = client.getdel(_CHALLENGE_KEY_PREFIX + key)
            if raw is not None:
                return _decode_state(raw if isinstance(raw, str) else raw.decode())
        except Exception as exc:  # noqa: BLE001
            logger.warning("webauthn: ошибка Redis (%s)", exc)
    item = _challenges.pop(key, None)
    if item is None or item[1] <= time.monotonic():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "webauthn challenge expired"},
        )
    return item[0]


def _credential_id_of(credential: AttestedCredentialData) -> str:
    return websafe_encode(credential.credential_id)


def _to_credential(raw: bytes) -> AttestedCredentialData:
    return AttestedCredentialData(raw)


def _challenge_of(credential: dict) -> str:
    """Достаёт challenge из clientDataJSON ответа аутентификатора."""
    client_data = (credential.get("response") or {}).get("clientDataJSON") or ""
    try:
        raw = base64.urlsafe_b64decode(
            client_data + "=" * (-len(client_data) % 4)
        )
        challenge = json.loads(raw.decode("utf-8")).get("challenge") or ""
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "webauthn verification failed"},
        ) from exc
    if not challenge:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "webauthn verification failed"},
        )
    return challenge.rstrip("=")


def _verify_user_handle(credential: dict, user_db: User) -> None:
    """userHandle из ответа (если есть) обязан совпадать с владельцем ключа."""
    handle = (credential.get("response") or {}).get("userHandle")
    if not handle:
        # у не-resident ключей userHandle может отсутствовать
        return
    try:
        handle_bytes = base64.urlsafe_b64decode(handle + "=" * (-len(handle) % 4))
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "webauthn verification failed"},
        ) from exc
    if handle_bytes != str(user_db.id).encode():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": "webauthn verification failed"},
        )


class WebauthnService:
    def __init__(self, db: Session):
        self.__db = db
        self.__user_manager = UserManager(db)
        self.__auth_service = AuthService(db)

    # ------------------------------------------------------------------
    # привязка ключа (после входа по паролю, в настройках аккаунта)
    # ------------------------------------------------------------------
    def register_options(self, user_id: int) -> dict:
        user_db = self.__user_manager.get_user_by_id_or_raise_if_not_found(user_id)
        credentials = get_credentials_by_user_db(self.__db, user_id)

        if len(credentials) >= _MAX_CREDENTIALS_PER_USER:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "webauthn too many credentials"},
            )

        user_entity = PublicKeyCredentialUserEntity(
            id=str(user_db.id).encode(),
            name=user_db.email,
            display_name=user_db.email,
        )
        options, state = _server.register_begin(
            user_entity,
            [_to_credential(cred.public_key) for cred in credentials],
            resident_key_requirement=ResidentKeyRequirement.REQUIRED,
            user_verification=UserVerificationRequirement.REQUIRED,
        )
        _save_challenge(f"register:{user_id}", state)
        return dict(options)

    def register_verify(
        self, user_id: int, response: dict, name: str = ""
    ) -> dict:
        state = _take_challenge(f"register:{user_id}")

        try:
            auth_data = _server.register_complete(state, response)
        except HTTPException:
            raise
        except (ValueError, TypeError, KeyError) as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "webauthn verification failed"},
            ) from exc

        if auth_data.credential_data is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "webauthn verification failed"},
            )

        credential = AttestedCredentialData(auth_data.credential_data)
        credential_id = _credential_id_of(credential)

        existing = get_credential_by_credential_id_db(self.__db, credential_id)
        if existing is not None:
            if existing.user_id == user_id:
                # ключ уже привязан к этому аккаунту — тишина, но без ошибки
                return {"message": "credential already registered"}
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "webauthn credential already registered"},
            )

        credential_db = create_credential_db(
            db=self.__db,
            user_id=user_id,
            credential_id=credential_id,
            public_key=bytes(auth_data.credential_data),
            sign_count=auth_data.counter,
            name=(name or "").strip()[:64] or _DEFAULT_CREDENTIAL_NAME,
        )
        return {
            "message": "credential registered",
            "credential": self.__serialize(credential_db),
        }

    def list_credentials(self, user_id: int) -> list[dict]:
        return [
            self.__serialize(credential)
            for credential in get_credentials_by_user_db(self.__db, user_id)
        ]

    def delete_credential(self, user_id: int, credential_id: str) -> dict:
        credential_db = get_credential_by_credential_id_db(
            self.__db, credential_id
        )
        if credential_db is None or credential_db.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "webauthn credential not found"},
            )
        delete_credential_db(self.__db, credential_db)
        return {"message": "credential deleted"}

    # ------------------------------------------------------------------
    # вход по ключу
    # ------------------------------------------------------------------
    def login_options(self, email: str = "") -> dict:
        """Шаг 1 входа по ключу.

        С почтой — браузеру отдаются только ключи этого пользователя
        (allowCredentials). Без почты — usernameless-вход: challenge
        уходит без allowCredentials, браузер сам покажет все
        discoverable-ключи домена, аккаунт будет найден по ключу из
        ответа на шаге 2. Вход по ключу не требует ввода почты.
        """
        email = (email or "").strip().lower()
        credentials: list[WebauthnCredential] = []

        if email:
            user_db = get_user_by_email_quietly(self.__db, email)
            if user_db is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail={"error": "webauthn not available"},
                )
            credentials = get_credentials_by_user_db(self.__db, user_db.id)
            if not credentials:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail={"error": "webauthn not available"},
                )

        options, state = _server.authenticate_begin(
            [_to_credential(cred.public_key) for cred in credentials],
            user_verification=UserVerificationRequirement.REQUIRED,
        )
        public_key = dict(options)["publicKey"]
        # ключ сессии — сам challenge: одноразовый, TTL 300 секунд,
        # при verify достаётся по нему же (из clientDataJSON ответа)
        _save_challenge(f"login:{public_key['challenge'].rstrip('=')}", state)
        return dict(options)

    def login_verify(self, response: Response, email: str, credential: dict) -> dict:
        """Шаг 2 входа по ключу: проверка подписи и выпуск сессии.

        Без почты (usernameless) владелец ключа определяется по
        credential_id из ответа аутентификатора. Все проверки сохранены:
        одноразовый challenge, подпись публичным ключом, счётчик,
        сверка userHandle, email_verified.
        """
        email = (email or "").strip().lower()
        challenge = _challenge_of(credential)
        # одноразовый challenge — защита от повторного использования ответа
        state = _take_challenge(f"login:{challenge}")

        raw_id = (credential.get("rawId") or credential.get("id") or "").rstrip(
            "="
        )
        if not raw_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "webauthn verification failed"},
            )

        # при usernameless-входе почта неизвестна — находим аккаунт по ключу
        credential_db = get_credential_by_credential_id_db(self.__db, raw_id)
        if credential_db is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "webauthn not available"},
            )

        user_db = get_user_by_id_db(self.__db, credential_db.user_id)
        if user_db is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "webauthn not available"},
            )

        # почта указана — ключ обязан принадлежать именно этому аккаунту
        if email and user_db.email.strip().lower() != email:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "webauthn not available"},
            )

        # аутентификатор присылает userHandle — сверяем с владельцем ключа
        _verify_user_handle(credential, user_db)

        # блокировка администратором: вход по ключу тоже закрыт
        self.__user_manager.raise_exception_if_user_is_blocked(user_db.is_blocked)

        try:
            verified = _server.authenticate_complete(
                state,
                [_to_credential(credential_db.public_key)],
                credential,
            )
        except HTTPException:
            raise
        except (ValueError, TypeError, KeyError) as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "webauthn verification failed"},
            ) from exc

        # счётчик подписей: растёт только у настоящего ключа, клон откатится
        new_counter = getattr(verified, "counter", None) or 0
        if new_counter > credential_db.sign_count:
            update_sign_count_db(self.__db, credential_db, new_counter)

        # те же проверки, что и при входе по паролю; почту отдаём фронту —
        # при usernameless-входе она иначе неизвестна, а нужна для
        # страницы ввода кода подтверждения
        if not user_db.email_verified:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "error": "email not verified",
                    "email": user_db.email,
                },
            )

        self.__auth_service.create_session(response, user_db.id, user_db.role)

        return {
            "message": "logged in",
            "is_approved": user_db.is_approved,
            "email_verified": user_db.email_verified,
        }

    def reauth_verify(self, user_id: int, credential: dict) -> None:
        """Повторная аутентификация админа ключом (без выпуска сессии).

        Используется перед блокировкой/разблокировкой пользователя.
        Challenge выдаёт обычный login/options (ключами админа), здесь
        проверяется подпись и то, что ключ принадлежит именно админу,
        совершающему действие.
        """
        challenge = _challenge_of(credential)
        # одноразовый challenge — тот же ключ, что и при входе
        state = _take_challenge(f"login:{challenge}")

        raw_id = (credential.get("rawId") or credential.get("id") or "").rstrip(
            "="
        )
        if not raw_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "webauthn verification failed"},
            )

        credential_db = get_credential_by_credential_id_db(self.__db, raw_id)
        if credential_db is None or credential_db.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": "you are not allowed to perform this action"},
            )

        user_db = get_user_by_id_db(self.__db, credential_db.user_id)
        if user_db is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "webauthn not available"},
            )

        _verify_user_handle(credential, user_db)

        try:
            verified = _server.authenticate_complete(
                state,
                [_to_credential(credential_db.public_key)],
                credential,
            )
        except HTTPException:
            raise
        except (ValueError, TypeError, KeyError) as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "webauthn verification failed"},
            ) from exc

        new_counter = getattr(verified, "counter", None) or 0
        if new_counter > credential_db.sign_count:
            update_sign_count_db(self.__db, credential_db, new_counter)

    @staticmethod
    def __serialize(credential_db: WebauthnCredential) -> dict:
        return {
            "credential_id": credential_db.credential_id,
            "name": credential_db.name,
            "created_at": credential_db.created_at.isoformat()
            if credential_db.created_at
            else None,
        }


def get_user_by_email_quietly(db: Session, email: str) -> User | None:
    return get_user_by_email_db(db, email)
