from sqlalchemy.orm import Session

from db.models.webauthn_credential import WebauthnCredential


def get_credentials_by_user_db(db: Session, user_id: int) -> list[WebauthnCredential]:
    return (
        db.query(WebauthnCredential)
        .filter(WebauthnCredential.user_id == user_id)
        .order_by(WebauthnCredential.created_at.asc())
        .all()
    )


def get_credential_by_credential_id_db(
    db: Session, credential_id: str
) -> WebauthnCredential | None:
    return (
        db.query(WebauthnCredential)
        .filter(WebauthnCredential.credential_id == credential_id)
        .first()
    )


def create_credential_db(
    db: Session,
    user_id: int,
    credential_id: str,
    public_key: bytes,
    sign_count: int,
    name: str,
) -> WebauthnCredential:
    credential_db = WebauthnCredential(
        user_id=user_id,
        credential_id=credential_id,
        public_key=public_key,
        sign_count=sign_count,
        name=name,
    )
    db.add(credential_db)
    db.commit()
    db.refresh(credential_db)
    return credential_db


def update_sign_count_db(db: Session, credential_db: WebauthnCredential, sign_count: int):
    credential_db.sign_count = sign_count
    db.add(credential_db)
    db.commit()


def delete_credential_db(db: Session, credential_db: WebauthnCredential):
    db.delete(credential_db)
    db.commit()
