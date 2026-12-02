from sqlalchemy.orm import Session

from db.models.public_profile import PublicProfile
from db.schemas.public_profile.public_profile import (
    PublicProfileCreateSchema,
    PublicProfileUpdateSchema,
)


def get_public_profile_by_slug_db(db: Session, slug: str) -> type(PublicProfile) | None:
    return (
        db.query(PublicProfile).filter(PublicProfile.slug == slug).first()
    )


def get_public_profile_by_id_db(
    db: Session, profile_id: int
) -> type(PublicProfile) | None:
    return db.query(PublicProfile).filter(PublicProfile.id == profile_id).first()


def get_public_profiles_db(db: Session) -> list[type(PublicProfile)]:
    return db.query(PublicProfile).order_by(PublicProfile.id.desc()).all()


def create_public_profile_db(
    db: Session,
    profile: PublicProfileCreateSchema,
    creator_id: int,
) -> type(PublicProfile):
    profile_db = PublicProfile(
        slug=profile.slug,
        name=profile.name,
        photo_path=profile.photo_path,
        badges=list(profile.badges),
        content=[block.model_dump() for block in profile.content],
        is_published=profile.is_published,
        creator_id=creator_id,
    )
    db.add(profile_db)
    db.commit()
    db.refresh(profile_db)
    return profile_db


def update_public_profile_db(
    db: Session,
    profile_db: type(PublicProfile),
    profile_data: PublicProfileUpdateSchema,
) -> type(PublicProfile):
    # None — поля не передано, значит не трогаем (как в участниках)
    if profile_data.slug is not None:
        profile_db.slug = profile_data.slug
    if profile_data.name is not None:
        profile_db.name = profile_data.name
    if profile_data.photo_path is not None:
        profile_db.photo_path = profile_data.photo_path
    if profile_data.badges is not None:
        profile_db.badges = list(profile_data.badges)
    if profile_data.content is not None:
        profile_db.content = [block.model_dump() for block in profile_data.content]
    if profile_data.is_published is not None:
        profile_db.is_published = profile_data.is_published

    db.add(profile_db)
    db.commit()
    db.refresh(profile_db)
    return profile_db


def delete_public_profile_db(db: Session, profile_db: type(PublicProfile)) -> None:
    db.delete(profile_db)
    db.commit()
