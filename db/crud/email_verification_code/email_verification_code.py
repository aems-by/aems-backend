from datetime import datetime

from sqlalchemy.orm import Session

from db.models.email_verification_code import EmailVerificationCode


def create_email_verification_code_db(
    db: Session, user_id: int, code_hash: str, expires_at: datetime
) -> EmailVerificationCode:
    # у пользователя хранится только один активный код:
    # старый удаляется, чтобы повторная отправка инвалидировала предыдущий
    delete_email_verification_code_by_user_id_db(db, user_id)
    code_db = EmailVerificationCode(
        user_id=user_id,
        code_hash=code_hash,
        expires_at=expires_at,
        attempts=0,
    )
    db.add(code_db)
    db.commit()
    db.refresh(code_db)
    return code_db


def get_email_verification_code_by_user_id_db(
    db: Session, user_id: int
) -> EmailVerificationCode | None:
    return (
        db.query(EmailVerificationCode)
        .filter(EmailVerificationCode.user_id == user_id)
        .first()
    )


def update_email_verification_code_attempts_db(
    db: Session, code_id: int, attempts: int
):
    (
        db.query(EmailVerificationCode)
        .filter(EmailVerificationCode.id == code_id)
        .update({"attempts": attempts})
    )
    db.commit()


def delete_email_verification_code_by_user_id_db(db: Session, user_id: int):
    (
        db.query(EmailVerificationCode)
        .filter(EmailVerificationCode.user_id == user_id)
        .delete()
    )
    db.commit()
