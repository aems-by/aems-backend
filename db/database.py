from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker, AsyncAttrs
from sqlalchemy.orm import declarative_base
from config import get_settings

settings = get_settings()

SQLALCHEMY_DATABASE_URL_ASYNC = f"{settings.db}+asyncpg://{settings.db_user}:{settings.db_password}@{settings.db_host}/{settings.db_name}"
SQLALCHEMY_DATABASE_URL = f"{settings.db}://{settings.db_user}:{settings.db_password}@{settings.db_host}/{settings.db_name}"

async_engine = create_async_engine(
    SQLALCHEMY_DATABASE_URL_ASYNC,
    pool_size=150,
    max_overflow=200,
    pool_timeout=15,
    pool_recycle=1800
)

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False
)

Base = declarative_base(cls=AsyncAttrs)
