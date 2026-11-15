import importlib
import os
import pkgutil
import sys

import db.models  # noqa

# импортируем все модели, чтобы SQLAlchemy разрешил все relationships
for mod in pkgutil.iter_modules(db.models.__path__):
    if mod.name != "__init__":
        importlib.import_module(f"db.models.{mod.name}")

from db.database import SessionLocal
from db.schemas.user.user_create import UserCreateSchema
from db.crud.user.user import create_user_db, pwd_context
from db.models.user import User

# Учётные данные администратора задаются через переменные окружения.
email = os.environ.get("ADMIN_EMAIL", "admin@example.com")
password = os.environ.get("ADMIN_PASSWORD", "CHANGE_ME")
if password == "CHANGE_ME":
    print(
        "Set ADMIN_PASSWORD (and optionally ADMIN_EMAIL) before running:\n"
        '  Windows: set ADMIN_PASSWORD=... && python create_admin.py\n'
        "  Linux:   ADMIN_PASSWORD=... python create_admin.py"
    )
    sys.exit(1)

db = SessionLocal()
try:
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        print(
            "ALREADY EXISTS id=%s role=%s approved=%s hash_ok=%s"
            % (
                existing.id,
                existing.role,
                existing.is_approved,
                pwd_context.verify(password, existing.hashed_password),
            )
        )
    else:
        u = UserCreateSchema(
            email=email,
            first_name="Super",
            second_name="Admin",
            third_name="Admin",
            phone="+375(22)123-45-67",
            role="admin",
            password=password,
            is_approved=True,
            educational_institution="BCloud",
        )
        created = create_user_db(db, u)
        print(
            "CREATED id=%s role=%s approved=%s hash_ok=%s"
            % (
                created.id,
                created.role,
                created.is_approved,
                pwd_context.verify(password, created.hashed_password),
            )
        )
finally:
    db.close()
