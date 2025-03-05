from typing import cast

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session
from sqlalchemy import ColumnElement
from db.models.annotations import Annotation
from db.schemas.annotation.annotation_create import AnnotationCreateSchema
from db.schemas.annotation.annotation_update import AnnotationUpdateSchema


async def get_annotations_db(db: AsyncSession, offset: int, limit: int) -> list[Annotation]:
    annotations_db = await db.execute(
        select(Annotation).offset(offset).limit(limit)
    )
    return list(annotations_db.scalars().all())


async def get_annotation_by_name_db(db: AsyncSession, text: str) -> Annotation | None:
    annotation_db = await db.execute(
        select(Annotation)
        .filter(cast("ColumnElement[bool]", Annotation.text == text))
    )
    return annotation_db.scalars().first()


async def get_annotation_by_id_db(
    db: AsyncSession, annotation_id: int, user_id: int
) -> Annotation | None:
    annotation_db = await db.execute(
        select(Annotation)
        .filter(
            and_(
                cast("ColumnElement[bool]", Annotation.id == annotation_id),
                cast("ColumnElement[bool]", Annotation.owner_id == user_id),
            )
        )
    )
    return annotation_db.scalars().first()


async def create_annotation_db(
    db: AsyncSession, user_id: int, annotation_data: AnnotationCreateSchema
):
    annotation_db = Annotation(owner_id=user_id, text=annotation_data.text)
    db.add(annotation_db)
    await db.commit()


async def update_annotation_db(
    db: AsyncSession, annotation_db: Annotation, annotation_data: AnnotationUpdateSchema
):
    annotation_db.text = annotation_data.new_text
    db.add(annotation_db)
    await db.commit()


async def delete_annotation_db(db: AsyncSession, annotation_db: Annotation):
    await db.delete(annotation_db)
    await db.commit()
