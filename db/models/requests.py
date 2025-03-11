from typing import TYPE_CHECKING

from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import relationship, Mapped

from db.database import Base

if TYPE_CHECKING:
    from db.models.responses import Response


class Request(Base):
    __tablename__ = "requests"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    timestamp: str = Column(String)
    url: str = Column(String)
    method: str = Column(String)
    headers: str = Column(String)
    query_params: str = Column(String)
    path_params: str = Column(String)
    body: str = Column(String)

    filename: str = Column(String)

    response: Mapped["Response"] = relationship(
        "Response", uselist=False, backref="requests", lazy="selectin"
    )
