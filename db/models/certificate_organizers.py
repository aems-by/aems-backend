from sqlalchemy import Column, Integer, ForeignKey, Boolean, String, UniqueConstraint, DateTime
from sqlalchemy.orm import mapped_column, Mapped, relationship

from db.database import Base


class CertificateOrganizer(Base):
    __tablename__ = "certificate_organizers"

    id: int = Column(Integer, primary_key=True, autoincrement=True)

    certificate_id: Mapped[int] = mapped_column(ForeignKey("certificate.id", ondelete="CASCADE"))
    organizer_id: Mapped[int] = mapped_column(ForeignKey("organizer.id", ondelete="CASCADE"))

    __table_args__ = (
        UniqueConstraint("certificate_id", "organizer_id", name="_certificate_id__organizer_id"),
    )
