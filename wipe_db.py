"""Полная очистка БД: остаётся только один администратор.

Запускать из каталога проекта на сервере:
    venv/bin/python wipe_db.py

Что делает:
  1. Останавливает травматичные зависимости: удаляет строки из всех
     таблиц (TRUNCATE ... CASCADE), схема таблиц сохраняется.
  2. Создаёт одного администратора info@aems.by с проверенной почтой
     (email_verified=True — иначе вход по паролю будет закрыт).

Пароль задаётся переменной окружения ADMIN_PASSWORD (по умолчанию
используется значение по умолчанию, см. ниже).
"""

import importlib
import os
import pkgutil

import db.models  # noqa: F401

# импортируем все модели, чтобы SQLAlchemy знал обо всех таблицах
for mod in pkgutil.iter_modules(db.models.__path__):
    if mod.name != "__init__":
        importlib.import_module(f"db.models.{mod.name}")

from sqlalchemy import text  # noqa: E402

from db.database import SessionLocal, engine  # noqa: E402
from db.crud.user.user import pwd_context  # noqa: E402
from db.models.user import User  # noqa: E402

ADMIN_EMAIL = "info@aems.by"
# пароль по умолчанию — можно переопределить переменной окружения
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "AemsAdmin2026!")


def wipe() -> list[str]:
    """Удаляет данные из всех таблиц, возвращает их имена."""
    with engine.begin() as conn:
        tables = conn.execute(
            text(
                "SELECT tablename FROM pg_tables "
                "WHERE schemaname = 'public' AND tablename <> 'alembic_version'"
            )
        ).fetchall()
        names = [row[0] for row in tables]
        if not names:
            return []
        # CASCADE снимает ограничения FK между таблицами; RESTART IDENTITY
        # обнуляет счётчики id
        quoted = ", ".join(f'"{name}"' for name in names)
        conn.execute(
            text(f"TRUNCATE TABLE {quoted} RESTART IDENTITY CASCADE")
        )
    return names


def create_admin() -> str:
    """Создаёт администратора, возвращает сообщение о результате."""
    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == ADMIN_EMAIL).first()
        if existing:
            # почта обязательна подтверждённой для входа по паролю
            existing.email_verified = True
            existing.is_approved = True
            existing.is_blocked = False
            existing.role = "admin"
            existing.hashed_password = pwd_context.hash(ADMIN_PASSWORD)
            db.commit()
            return f"EXISTING_UPDATED id={existing.id}"

        admin = User(
            email=ADMIN_EMAIL,
            hashed_password=pwd_context.hash(ADMIN_PASSWORD),
            first_name="Admin",
            second_name="AEMS",
            third_name="Admin",
            phone="+375(22)123-45-67",
            role="admin",
            is_approved=True,
            email_verified=True,
            personal_data_consent=True,
            user_agreement_accepted=True,
        )
        db.add(admin)
        db.commit()
        db.refresh(admin)
        return f"CREATED id={admin.id}"
    finally:
        db.close()


if __name__ == "__main__":
    wiped = wipe()
    print(f"Очищено таблиц: {len(wiped)}")
    print("Админ:", create_admin())
    print(f"Логин: {ADMIN_EMAIL}")
    print(f"Пароль: {ADMIN_PASSWORD}")
