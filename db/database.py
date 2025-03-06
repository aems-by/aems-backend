from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker, AsyncAttrs
from sqlalchemy.orm import declarative_base
from config import get_settings

settings = get_settings()

SQLALCHEMY_DATABASE_URL = f"{settings.db}+asyncpg://{settings.db_user}:{settings.db_password}@{settings.db_host}/{settings.db_name}"

async_engine = create_async_engine(SQLALCHEMY_DATABASE_URL)

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    autoflush=False,
    autocommit=False
)

class Base(AsyncAttrs, declarative_base()):
    pass
