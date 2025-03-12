import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from db.models.certifiacte import Certificate


async def get_certificate_by_filter_db(
    db: AsyncSession, first: bool = False, **filters
):
    query = select(Certificate)
    
    # чтобы не было 100500 ифов и повторений делаем фильтры через словарь
    for key, value in filters.items():
        if value is not None:
            if isinstance(value, str):
                query = await db.execute(query.filter(getattr(Certificate, key).ilike(f"%{value}%")))
            else:
                query = await db.execute(query.filter(getattr(Certificate, key) == value))

    return query.scalars().first() if first else query.scalars().all()    


async def create_certificate_db(
    db: AsyncSession, certificate_model: type(Certificate)
):
    db.add(certificate_model)
    await db.commit()


async def create_certificate_batch_db(
    db: AsyncSession, certificates: list[type(Certificate)]
):
    db.add_all(certificates)
    await db.commit()