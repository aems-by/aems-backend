<div align="center">

# aems.by — Backend

### REST API платформы управления мероприятиями

[![Python](https://img.shields.io/badge/Python-3.12-3776ab?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169e1?style=flat-square&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-d71f00?style=flat-square&logo=sqlalchemy&logoColor=white)](https://www.sqlalchemy.org/)

</div>

---

Бэкенд платформы **aems.by** — REST API для проведения соревнований:
аутентификация, управление мероприятиями и участниками, турнирная логика,
генерация документов и рассылка писем.

## Стек

| Компонент | Технология |
|---|---|
| Язык | Python 3.12 |
| Веб-фреймворк | FastAPI 0.111 |
| ORM | SQLAlchemy 2.0 |
| Валидация | Pydantic v2 |
| База данных | PostgreSQL (asyncpg / psycopg2) |
| Миграции | Alembic |
| Аутентификация | JWT в httpOnly-куках, RSA-шифрование паролей |
| Документы | ReportLab (PDF), wkhtmltopdf (протоколы), openpyxl / pandas (Excel) |
| Почта | SMTP, Jinja2-шаблоны, фоновая отправка через `BackgroundTasks` |
| Контейнеризация | Docker, GitHub Actions |

## Структура

```
championships-backend-dev/
├── main.py                  # Точка входа: app, CORS, middleware, роуты, статика
├── urls.py                  # Enum URLs — все пути API в одном месте
├── config.py                # Pydantic Settings (чтение .env)
├── create_admin.py          # Одноразовое создание администратора
│
├── db/
│   ├── database.py          # engine, SessionLocal, Base
│   ├── models/              # Модели SQLAlchemy (~33 таблицы)
│   ├── schemas/             # Pydantic-схемы (вход/выход API)
│   └── crud/                # SQL-запросы по сущностям
│
├── routes/                  # API-слой: <entity>.py + <entity>_service.py
├── managers/                # Бизнес-логика (30+ классов)
├── dependencies/            # get_db(), проверка авторизации
│
├── utils/
│   ├── protocol/            # Генерация итоговых протоколов (PDF)
│   └── excel/               # Генерация Excel-файлов
│
├── templates/               # Jinja2: письма и шаблоны протоколов
├── static/                  # Шрифты, изображения, файлы для скачивания
├── telegram_bot/            # Уведомления об ошибках в Telegram
│
├── alembic/                 # Миграции PostgreSQL
├── alembic.ini
├── Dockerfile               # Сборка образа (включает wkhtmltopdf)
├── .github/workflows/       # CI: сборка и пуш Docker-образа
└── requirements.txt
```

## API

Все пути объединены в `urls.py` (Enum `URLs`). Основные префиксы:

| Префикс | Назначение |
|---|---|
| `/api/auth` | Вход, выход, сброс пароля, подтверждение почты |
| `/api/user` | Профиль, регистрация, управление пользователями |
| `/api/event` | Мероприятия, номинации, публикация |
| `/api/team`, `/api/participant` | Команды и участники |
| `/api/match` | Матчи, результаты, судейство |
| `/api/tournament` | Турнирная логика: сетки, группы, плей-офф |
| `/api/appeal` | Обращения пользователей |
| `/api/system_notice` | Системные письма |

Полная интерактивная документация — **Swagger UI** на `/docs` после запуска.

### Аутентификация

- Пароль шифруется на клиенте RSA-публичным ключом и расшифровывается
  бэкендом приватным (`private.pem`).
- После входа выдаётся JWT в httpOnly-куке — токен недоступен из JS.
- Роли: `admin`, `judge`, `specialist`. Проверка прав — в
  `dependencies/dependencies.py`.

### Регистрация и подтверждение почты

```
POST /api/user/register
        │  создаётся пользователь (is_approved=false, email_verified=false)
        │  на почту уходит одноразовый 6-значный код
        ▼
POST /api/auth/verify_email_code?email&code
        │  код проверяется (15 мин жизни, 5 попыток), почта подтверждена
        ▼
POST /api/auth/login          → до одобрения: кабинет + баннер ожидания
        │                       (доступны только разделы поддержки)
        ▼
PATCH /api/user/user_approve  → администратор одобряет,
                                 пользователю уходит письмо-приветствие
```

`POST /api/auth/resend_verification_code` — повторная отправка кода
(не чаще одного раза в 60 секунд).

## Запуск

```bash
# 1. Виртуальное окружение
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# 2. Зависимости
pip install -r requirements.txt

# 3. Конфигурация
cp example.env .env               # заполните DB_*, MAIL_*, секреты

# 4. Миграции
alembic upgrade head

# 5. Запуск
uvicorn main:app --host 0.0.0.0 --port 8000
```

Swagger: `http://localhost:8000/docs`.

### Создание администратора

```bash
python create_admin.py
```

Скрипт создаёт администратора (или сообщает, что уже существует). Учётные
данные задаются через переменные окружения — см. `.env.example`.

## Docker

```bash
docker build -t aems-backend .
docker run -p 8000:8000 --env-file .env aems-backend
```

Образ включает `wkhtmltopdf` — он необходим для генерации PDF-протоколов.

CI (`.github/workflows/`) собирает и пушит образ при пуше в ветки `dev`
и `main`. Переменные `DOCKER_USER` / `DOCKER_PASSWORD` и RSA-ключи
настраиваются как **secrets** репозитория.

## Тесты

```bash
pytest
```

## Конфигурация

Смотрите `example.env`. **Не коммитить** реальный `.env` и `*.pem` —
эти файлы исключены через `.gitignore`.

| Переменная | Назначение |
|---|---|
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST` | Подключение к PostgreSQL |
| `APP_SECRET_KEY`, `JWT_TOKEN_SECRET` | Подпись сессий и токенов |
| `MAIL_HOST`, `MAIL_PORT`, `MAIL_USER_SENDER` | SMTP для писем |
| `DOMAIN_URL` | Базовый URL для ссылок в письмах |

## Лицензия

Проприетарное программное обеспечение. Все права защищены.

Вопросы: **info@b-cloud.xyz**
