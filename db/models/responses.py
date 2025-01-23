from typing import TYPE_CHECKING

from sqlalchemy import Column, Integer, String, ForeignKey, Boolean
from sqlalchemy.orm import relationship, Mapped

from db.database import Base

if TYPE_CHECKING:
    from db.models.requests import Request


class Response(Base):
    __tablename__ = "responses"

    id: int = Column(Integer, primary_key=True, autoincrement=True)
    timestamp: str = Column(String)
    status: str = Column(String)
    body: str = Column(String)
    traceback: str = Column(String)

    request_id: int = Column(Integer, ForeignKey("requests.id"))
