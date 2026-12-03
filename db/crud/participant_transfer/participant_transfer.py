from datetime import datetime

from sqlalchemy.orm import Session

from db.models.participant_transfer import ParticipantTransferCode


def create_transfer_code_db(
    db: Session,
    participant_id: int,
    sender_id: int,
    recipient_id: int,
    code_hash: str,
    expires_at: datetime,
) -> ParticipantTransferCode:
    # на одну пару «участник + отправитель» — только один активный код
    delete_transfer_codes_by_participant_db(db, participant_id, sender_id)
    code_db = ParticipantTransferCode(
        participant_id=participant_id,
        sender_id=sender_id,
        recipient_id=recipient_id,
        code_hash=code_hash,
        expires_at=expires_at,
        attempts=0,
    )
    db.add(code_db)
    db.commit()
    db.refresh(code_db)
    return code_db


def get_transfer_code_db(
    db: Session, participant_id: int, sender_id: int
) -> ParticipantTransferCode | None:
    return (
        db.query(ParticipantTransferCode)
        .filter(
            ParticipantTransferCode.participant_id == participant_id,
            ParticipantTransferCode.sender_id == sender_id,
        )
        .first()
    )


def update_transfer_code_attempts_db(db: Session, code_id: int, attempts: int):
    (
        db.query(ParticipantTransferCode)
        .filter(ParticipantTransferCode.id == code_id)
        .update({"attempts": attempts})
    )
    db.commit()


def mark_transfer_code_verified_db(db: Session, code_id: int):
    (
        db.query(ParticipantTransferCode)
        .filter(ParticipantTransferCode.id == code_id)
        .update({"verified_at": datetime.utcnow()})
    )
    db.commit()


def delete_transfer_code_db(db: Session, code_id: int):
    (
        db.query(ParticipantTransferCode)
        .filter(ParticipantTransferCode.id == code_id)
        .delete()
    )
    db.commit()


def delete_transfer_codes_by_participant_db(
    db: Session, participant_id: int, sender_id: int | None = None
):
    query = db.query(ParticipantTransferCode).filter(
        ParticipantTransferCode.participant_id == participant_id
    )
    if sender_id is not None:
        query = query.filter(ParticipantTransferCode.sender_id == sender_id)
    query.delete()
    db.commit()
