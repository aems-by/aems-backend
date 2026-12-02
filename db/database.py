from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from config import get_settings

settings = get_settings()

SQLALCHEMY_DATABASE_URL = f"{settings.db}://{settings.db_user}:{settings.db_password}@{settings.db_host}/{settings.db_name}"

# Явный размер пула: дефолты (5+10 на процесс) при нескольких
# uvicorn-воркерах упирались бы в max_connections PostgreSQL.
# pool_pre_ping — проверка соединения перед использованием (переживает
# рестарт/обрыв БД), pool_recycle — отбраковка «старых» соединений.
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    pool_size=10,
    max_overflow=10,
    pool_pre_ping=True,
    pool_recycle=1800,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()
