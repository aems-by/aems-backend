import datetime
from sqlalchemy.orm import Session

from db.models.certifiacte import Certificate


def get_certificate_by_filter_db(
    db: Session, first: bool = False, **filters
):
    query = db.query(Certificate)
    
    # чтобы не было 100500 ифов и повторений делаем фильтры через словарь
    for key, value in filters.items():
        if value is not None:
            attribute = getattr(Certificate, key)
            if isinstance(value, str):
                query = query.filter(getattr(Certificate, key).ilike(f"%{value}%"))
            else:
                query = query.filter(getattr(Certificate, key) == value)

    return query.first() if first else query.all()    


def create_certificate_db(
    db: Session, certificate_model: type(Certificate)
):
    db.add(certificate_model)
    db.commit()


def create_certificate_batch_db(
    db: Session, certificates: list[type(Certificate)]
):
    db.add_all(certificates)
    db.commit()