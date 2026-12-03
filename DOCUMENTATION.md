# AEMS.by — документация проекта

Полное описание платформы **aems.by** (Automated Event Management System) —
системы управления мероприятиями: соревнованиями, участниками, регистрациями,
судейством, сертификатами и публичными профилями.

Документ обновлён: декабрь 2026.

---

## 1. Обзор

AEMS решает задачи проведения соревнований/конкурсов:

- **Мероприятия** — создание, описание, номинации, регламент, публичные
  страницы и формы регистрации гостей.
- **Участники** — карточки, бейджи, статистика, документы.
- **Команды и составы** — привязка участников к командам и номинациям.
- **Судейство** — группы, турнирные сетки (олимпийская/на выбывание),
  критерии оценки, протоколы.
- **Сертификаты** — генерация PDF и публичная проверка подлинности.
- **Обратная связь и апелляции** — обращения участников и ответы организаторов.
- **Открытый API** — персональные API-ключи и вебхуки для интеграций.
- **Публичные профили** — страницы `aems.by/{slug}` с контент-блоками,
  бейджами и блоком «Яндекс Музыка».

### Репозитории

| Репозиторий | Ветка | Назначение |
|---|---|---|
| `github.com/aems-by/aems-backend` | `AEMS-1` | REST API (FastAPI) |
| `github.com/aems-by/aems-frontend` | `AEMS-1` | SPA (React 18) |

Локальные рабочие копии: `aems-backend-AEMS-1/`, `aems-frontend-AEMS-1/`.

### Стек

| Слой | Технологии |
|---|---|
| Бэкенд | Python 3.12, FastAPI 0.111, SQLAlchemy 2.0, Pydantic v2 |
| БД | PostgreSQL (`shared_buffers=2GB`, `max_connections=200`) |
| Кэш/лимиты | Redis (db1: rate-limit, WebAuthn-challenge, кэш трека Яндекса) |
| Фронтенд | React 18 (CRA + react-app-rewired), Redux Toolkit, Ant Design 5, i18n (ru/by) |
| Веб-сервер | nginx (терминал TLS, лимиты, раздача SPA), uvicorn ×8 воркеров |
| Почта/бот | Jinja2-шаблоны писем, Telegram-бот уведомлений |
| Яндекс Музыка | `yandex-music[ynison]` 3.2.2 (только на сервере) |

---

## 2. Инфраструктура и топология

Сервер: `201.58.181.127` (Ubuntu, доступ по SSH; deploy-скрипты используют
`.sshx` — ssh/scp-обёртка с паролем).

### Домены

| Адрес | Что раздаёт |
|---|---|
| `https://aems.by` | прод-SPA (`/home/www/chships/championships-frontend-live`) + API |
| `https://aems.by/api/*`, `/static/images/*`, `/static/files/*`, `/docs`, `/openapi.json`, `/redoc` | proxy → `127.0.0.1:8000` (uvicorn) |
| `https://aems.by/backend/*` | proxy → uvicorn с strip prefix (root-path `/backend`) |
| `https://event.aems.by`, `https://b-cloud.xyz` | тестовые/доп. окружения (сборки dev-каталога) |

### systemd-юниты

| Юнит | Команда |
|---|---|
| `championships-backend.service` | `uvicorn main:app --host 127.0.0.1 --port 8000 --workers 8 --limit-concurrency 500 --timeout-keep-alive 30`, cwd `/home/www/chships/championships-backend-dev` |
| `championships-frontend.service` | `serve -s championships-frontend-live -l 3002` (статика раздаётся nginx напрямую из live-каталога) |
| `championships-backend-test.service` / `championships-frontend-test.service` | тестовое окружение (порт 8010/3010) |

### nginx (масштабирование)

- `worker_processes auto`, `worker_connections 4096`, rlimit 65535.
- `limit_req_zone … rate=40r/s` (+ `burst=80 nodelay`) и
  `limit_conn … 64` на IP — защита от флуда.
- Статика SPA раздаётся с диска (`root …/frontend-live`), на бэкенд уходят
  только `/api`, `/static/*`, `/docs`.
- `X-Forwarded-For` формируется nginx; бэкенд берёт **последний** элемент
  заголовка (реальный клиент), чтобы заголовок нельзя было подделать,
  обращаясь к порту 8000 напрямую.
- Страница-заглушка `@api_down` / `app-down.html` при недоступности API.

### Нагрузка (проверено)

500 одновременных запросов → ~158 rps, без ответов 5xx; RAM ≈ 3.3/23 ГБ.
Пул SQLAlchemy `10+10`, uvicorn `--limit-concurrency 500`.

---

## 3. Архитектура бэкенда

```
main.py                 точка входа: middleware, CORS, create_all, роутеры
urls.py                 класс URLs — все пути и теги API (единый источник)
routes/<domain>/        HTTP-слои: <domain>.py (роуты) + <domain>_service.py
managers/               бизнес-логика (TokenManager, ParticipantManager, …)
db/models/              SQLAlchemy-модели (таблицы)
db/schemas/             Pydantic-схемы (вход/выход, валидация)
db/crud/                запросы к БД
dependencies/           FastAPI-зависимости (get_db, authorized_only, …)
utils/                  rate_limit, ip_access, ssrf, captcha, log_retention,
                        yandex_music, validation_util, protocol, …
middleware/             logging_middleware (журнал запросов/ответов)
templates/              Jinja2-шаблоны писем и протоколов
telegram_bot/           бот уведомлений
tests/                  pytest (login/logout/users/group_stage)
generated_code/         replay-скрипты ошибок (создаются автоматически)
alembic/                миграции (в проде автоматически НЕ запускаются)
```

### Соглашения

- Все пути API объявлены в `urls.py` (`URLs.<name>.value`), роуты подключаются
  в `main.py` через `app.include_router(...)`.
- Слои: рут → `*_service` → `manager` → `crud`. Схемы Pydantic
  отделяют контракт от ORM-моделей.
- Новые таблицы создаёт `Base.metadata.create_all` при импорте `main.py`
  (поэтому модель нужно импортировать в `main.py` **до** `create_all`).
  Изменения существующих колонок — вручную/alembic.

### Аутентификация и авторизация

- JWT в httpOnly-куке `Authorization=Bearer …`; пароли шифруются RSA
  (`cypher_manager`), секреты — в `.env` (`config.py`, см. `example.env`).
- Роли: `admin`, `judge`, `specialist`, `participant`.
  Зависимость `authorized_only` проверяет куку; роли — через
  `ProtectedRoute` (фронт) и проверки в сервисах (бэк).
- **IP-гейт полного доступа** (`utils/ip_access.py`): часть админских
  операций (публичные профили, выдача бейджей, рассылки) доступна только
  с `admin_full_access_ip` (201.58.181.127); `has_foreign_access` разрешает
  админу «полного доступа» видеть всех участников.
- **WebAuthn** (`routes/auth/webauthn.py`) — вход по аппаратному ключу;
  challenge хранится в Redis (переживает рестарты воркеров).
- **Turnstile** (Cloudflare) — fail-closed: недоступность siteverify → 403;
  применяется к публичным формам (в т.ч. отмена заявки — обязательная капча).
- **Rate-limit** (`utils/rate_limit.py`) — скользящее окно на Redis (db1),
  fallback на память процесса; лимиты: вход/коды, фидбек, апелляции,
  публичные эндпоинты Яндекс Музыки (30/10с на IP).

### Маскирование секретов

`SENSITIVE_FIELDS` в `main.py` (password, token, api_key, secret, code, …):
куки/заголовки авторизации и тела запросов маскируются до записи в журнал
`requests/responses`. Токен Яндекс Музыки в журнале также не появляется.

---

## 4. Основные домены API

Префиксы (полный перечень — `urls.py`):

| Префикс | Назначение |
|---|---|
| `/api/auth` | вход/выход, регистрация, сброс пароля, верификация почты, WebAuthn |
| `/api/event` | мероприятия, их описание, публичные списки |
| `/api/event_registration` | заявки на мероприятие: публичная регистрация, статус, отмена (капча), экспорт Excel |
| `/api/participant` | участники; `GET /public_card` — публичная карточка (без auth, email — только своим) |
| `/api/team*`, `/api/team_participant*` | команды и составы в номинациях |
| `/api/nomination*` | номинации, привязки судей, события номинаций |
| `/api/match`, `/api/race_round` | матчи, гонки-раунды, результаты |
| `/api/tournaments` | турнирные сетки/группы (олимпийская сетка, группы) |
| `/api/criteria` | критерии оценки, оценки судей |
| `/api/certificate` | генерация/выдача сертификатов PDF (wkhtmltopdf), публичная проверка |
| `/api/feedback`, `/api/appeal` | обращения и апелляции (rate-limit 5/600с, ответы 20/60с) |
| `/api/system_notice` | системные уведомления/рассылки писем (роль admin/judge/specialist) |
| `/api/user` | профиль пользователя, смена пароля, список пользователей |
| `/api/api_key` | персональные API-ключи (SHA-256-хэш в БД, показ один раз) |
| `/api/open` | открытый API по `X-Api-Key` |
| `/api/webhook` | вебхуки (подпись `secret`, SSRF-защита `utils/ssrf.py`, ретраи) |
| `/api/public_profile` | публичные профили + блок «Яндекс Музыка» |

---

## 5. Ключевые функциональные блоки

### 5.1 Мероприятия и регистрации

- Страница мероприятия публична; регистрация гостя — `EventRegisterForm`
  (Turnstile).
- Статус заявки: `events/check-registration` — lookup по email+событию,
  без авторизации; отмена заявки — только с капчей
  `action="cancel_registration"` (400 без токена).
- Организатор выгружает заявки в Excel.

### 5.2 Участники и бейджи

- Служебные бейджи: `bug, team, code, heart, security, lead, trophy, star,
  meh` («Душнила», иконка `MehOutlined`).
- Ставит/снимает только админ с адреса полного доступа
  (`ParticipantsService.update`, валидация списка в
  `db/schemas/participant/participant_update.py`).
- **Отображение**: бейджи видны всем посетителям публичной карточки
  `aems.by/participants/{id}` — IP-гейт на показе больше не применяется
  (раньше иконки рендерились только при `canManageProfile`).
- Бейджи шапки публичного профиля — тот же список
  (`ALLOWED_BADGES` в `db/schemas/public_profile/public_profile.py`).

### 5.3 Судейство и турниры

- `judgment/*` на фронте: настройки события, регистрации, групповая стадия,
  плей-офф, тайм-матчи, критерии.
- `utils/tournament_graph.py`, `utils/protocol.py` — граф турнира и
  генерация протоколов (PDF-шаблоны в `templates/`).

### 5.4 Публичные профили `aems.by/{slug}`

- Админ-раздел «Публичные профили» (список/создание/редактор) —
  только роль admin **и** адрес полного доступа.
- Профиль: шапка (имя, фото, бейджи, URL) + контент-блоки:
  `text`, `metrics`, `table`, `photos`, `achievements`, `yandex_music`.
- Контент хранится в `public_profile.content` (JSON) и валидируется
  дискриминатором `type` (Pydantic Union).

### 5.5 Блок «Яндекс Музыка»

Показывает текущий трек, автора, обложку и прогресс на публичном профиле.
**Все обращения к Яндексу — только с сервера**, браузер в API Яндекса не ходит.

**Данные:**

- Токен — таблица `yandex_music_tokens` (FK `profile_id` → `public_profile`,
  каскадное удаление). Токен **не** входит в `content` (он публичный) и
  никогда не отдаётся наружу: редактор получает только `{has_token}`.
- Модель `db/models/yandex_music.py`, схемы
  `db/schemas/public_profile/yandex_music.py`.

**Эндпоинты** (`routes/public_profile/public_profile.py`):

| Метод | Путь | Доступ |
|---|---|---|
| `PUT` | `/api/public_profile/{id}/yandex_music/token` | admin + полный IP; валидация токена (`Client(token).init()`): неверный → 400, Яндекс недоступен → 503 |
| `GET` | `…/yandex_music/token` | admin + полный IP → `{has_token}` |
| `DELETE` | `…/yandex_music/token` | admin + полный IP |
| `GET` | `…/yandex_music/track` | публично (профиль должен быть опубликован), rate-limit 30/10с |
| `GET` | `…/yandex_music/cover` | публично, rate-limit 30/10с, `Cache-Control: max-age=3600` |

**Получение трека** (`utils/yandex_music.py`):

1. `simple.get_state(token)` (Ynison, вебсокет) → текущий `Playable`,
   статус `PlayingStatus` (пауза/прогресс/длительность), активное устройство.
   Повтор один раз при `YnisonDeviceDisplacedError`.
2. Автор и обложка в Ynison отсутствуют → дотягиваются через
   `Client(token).tracks([id])` (`artists[].name`, `cover_uri` с паттерном
   `%% → 1000x1000`).
3. Таймаут Ynison → отдельная проверка токена, чтобы отличить
   «истёкший токен» (`reason=unauthorized`) от «Яндекс недоступен»
   (`reason=unavailable`).
4. Кэш в Redis db1 (`aems:ym:track:{id}`): успех — 30с, «ничего не играет»
   — 20с, ошибки — 60с, unauthorized — 300с; fallback на память процесса.
5. Публичный ответ — `YandexMusicTrackSchema`
   (`available, reason, playing, title, artists, has_cover, duration_ms,
   progress_ms, device, track_url`); серверное поле `_cover_url` отдаётся
   только прокси обложки.

**Прокси обложки:** allowlist хостов (`*.yandex.net/.ru/.com`,
`*.yastatic.net`, `*.yandexcloud.net`), только https, каждый редирект
проверяется заново (защита от SSRF), размер ≤ 5 МБ, `content-type: image/*`,
отдаётся стримингом по 64 КБ (журнал запросов не пишет бинарь целиком).

**Фронт:** `ProfileContentEditor.jsx` (поле токена с отдельными
API-вызовами, статус «сохранён», удаление), `PublicProfile.jsx`
(`YandexMusicBlock`: polling каждые 15с, локальный тик прогресса,
ссылка на трек, тег «Играет/Пауза», устройство; при `no_token`/ошибках
блок молчит, при `nothing_playing` — «Сейчас ничего не играет»).

**Журнал запросов:** бинарные ответы (image/*, pdf, …) логируются как
`<binary: …>`, NUL-байты вычищаются — иначе PostgreSQL отвергал запись
(фикс 500 на обложке).

---

## 6. Фронтенд

```
src/
  App.jsx, Layout.jsx, ProtectedRoute.jsx   маршрутизация и роли
  api/            axios-инстанс + модули по доменам (интерсептор
                  глобальных тостов с excludedUrls: /user/profile,
                  public_card, public_profile, …)
  components/     домены: participants, events, judgment, appeals,
                  publicProfile, publicProfiles, userSettings, auth,
                  checkRegistration, checkCertificate, apiDocs, wiki, …
  store/          Redux Toolkit: users, events, participants, team, languages
  const/index.jsx роли, ParticipantBadges, ROUTER_ROUTES, API_URL, SITE_URL
  translations/   ru.json / by.json (i18next)
  sass/           light/dark темы; у секций — свои папки sass/
  errors/         карта кодов ошибок (ERRORS.getError)
```

### Основные маршруты (`ROUTER_ROUTES`)

| Путь | Страница | Доступ |
|---|---|---|
| `/` | вход | публично |
| `/auth/first_login`, `/reset_password`, `/email_verification`, `/verify-email` | флоу авторизации | публично |
| `/participants`, `/participants/:id` | список и карточка участника | авторизован (карточка публична по API) |
| `/users` | управление пользователями | admin |
| `/public-profiles`, `/public-profiles/new`, `/public-profiles/:id` | публичные профили | admin |
| `/:slug` | публичный профиль | публично |
| `/settings` | настройки (+ секретное меню `?r=open_dev_menu`) | авторизован |
| `/events`, `/events/:id`, `/events/:id/register`, `/events/check-registration`, `/events/check-certificate` | мероприятия и регистрации | частично публично |
| `/judgment/events/*` | судейство (сетки, критерии, тайм-матчи) | admin/judge/specialist |
| `/analytics` | аналитика | admin/judge |
| `/appeals/manage` | управление обращениями | judge |
| `/api-docs`, `/wiki`, `/about`, `/legal/*` | документация и справка | публично |

### Сборка и деплой фронта

- `.env`: `REACT_APP_API_URL` (в проде пусто → запросы идут на тот же origin).
- Сборка: `npm run build` (react-app-rewired) в
  `/home/www/chships/championships-frontend-dev`, результат rsync-ится в
  `/home/www/chships/championships-frontend-live`.
- Сборка запускается через `nohup … > /tmp/fe_build.log` (SSH-сессия
  обрывается по таймауту 60с).

---

## 7. Безопасность (итоги аудита)

Закрыто и задеплоено:

- **Критично/высоко:** LFI в PDF, IDOR, email-бомбинг, SSRF в вебхуках,
  шифрование/хэширование (API-ключи → SHA-256, показ один раз),
  WebAuthn-challenge в Redis.
- **Среднее/низкое:** rate-limit (фидбек 5/600с, апелляции 5/600с,
  ответы 20/60с), обязательная капча при отмене заявки, автоэскейп Jinja2,
  роль-проверка рассылок (`__require_staff`: admin/judge/specialist),
  CORS без `http://` прод-доменов, санитизация `Content-Disposition`,
  fail-closed Turnstile, `debug=False`, XFF — последний элемент.
- **Журнал запросов** (`middleware/logging_middleware.py`): маскировка
  кук/заголовков/тел (`SENSITIVE_FIELDS`), запись первого чанка тела,
  replay-скрипты только при ошибках, retention 7 дней (lifespan-loop).
- **Статика:** заголовки nginx, раздача SPA с диска, `limit_req/limit_conn`.
- `/docs`, `/openapi.json`, `/redoc` оставлены публично (по решению
  владельца) — через nginx на порт 8000.

Инструменты: `utils/ssrf.py` (все A/AAAA-записи, без редиректов),
`utils/captcha.py` (Turnstile), `utils/ip_access.py` (BY-сети + доп. CIDR
из `allowed_ip_cidrs`).

---

## 8. Конфигурация (`config.py` / `.env`)

Ключевые переменные (полный шаблон — `example.env`):

| Переменная | Назначение |
|---|---|
| `app_secret_key`, `jwt_token_secret`, `jwt_algorithm`, `jwt_token_expiration_time_days` | JWT/RSA |
| `db`, `db_name`, `db_user`, `db_password`, `db_host` | PostgreSQL |
| `mail_host/mail_port/mail_user_sender/mail_system_sender` | SMTP рассылок |
| `domain_url`, `events_url`, `first_login_with_token_url` | ссылки в письмах |
| `path_to_wkhtmltopdf`, `path_to_logo`, `*_template` | PDF и шаблоны |
| `telegram_bot_token`, `telegram_bot_username` | уведомления |
| `debug` | `"True"` отключает журнал запросов (в проде `"False"`) |
| `allowed_ip_cidrs` | допустимые IP/сети через запятую |
| `admin_full_access_ip` | адрес полного доступа (201.58.181.127) |
| `turnstile_secret`, `turnstile_hostnames` | Cloudflare Turnstile |
| `cookie_secure` | Secure-флаг кук (прод: true) |

---

## 9. Деплой и эксплуатация

### Деплой бэкенда

```bash
# 1. скопировать изменённые файлы (по одному)
COPYFILE_DISABLE=1 ./.sshx scp aems-backend-AEMS-1/<file> \
  root@201.58.181.127:/home/www/chships/championships-backend-dev/<file>

# 2. проверить импорт (создаёт новые таблицы через create_all)
./.sshx ssh "cd /home/www/chships/championships-backend-dev && \
  find . -name '._*' -delete && venv/bin/python -c 'import main'"

# 3. рестарт
./.sshx ssh "systemctl restart championships-backend.service && \
  sleep 4 && systemctl is-active championships-backend.service"
```

Зависимости: `venv/bin/pip install -r requirements.txt`
(для Яндекс Музыки нужен `yandex-music[ynison]==3.2.2`).

### Деплой фронта

```bash
# scp изменённых файлов в championships-frontend-dev, затем:
./.sshx ssh "cd /home/www/chships/championships-frontend-dev && \
  find src -name '._*' -delete; \
  nohup bash -c 'npm run build' > /tmp/fe_build.log 2>&1 &"
# дождаться «Compiled», затем:
./.sshx ssh "rsync -a --delete \
  /home/www/chships/championships-frontend-dev/build/ \
  /home/www/chships/championships-frontend-live/"
```

### Полезные команды

```bash
# логи бэка
./.sshx ssh "journalctl -u championships-backend --since '10 min ago' --no-pager | tail -50"

# админ-JWT для ручных тестов (роли в БД: admin/judge)
./.sshx ssh "cd /home/www/chships/championships-backend-dev && \
  venv/bin/python /tmp/gen_token.py <uid> admin"
# тесты с IP-гейтом — с самого сервера:
curl -H "Cookie: Authorization=Bearer <JWT>" \
     -H "X-Forwarded-For: 201.58.181.127" http://127.0.0.1:8000/api/...

# публичные проверки
curl https://aems.by/api/public_profile/slug/<slug>
curl https://aems.by/api/public_profile/<id>/yandex_music/track
```

### Коммиты/пуш

Ветка обеих репозиториев — `AEMS-1`:

```bash
git push "https://ghp_<TOKEN>@github.com/aems-by/aems-backend.git"  main:AEMS-1
git push "https://ghp_<TOKEN>@github.com/aems-by/aems-frontend.git" main:AEMS-1
```

---

## 10. Тесты

- `tests/` (pytest): вход/выход, пользователи, групповая стадия;
  запуск из каталога бэка: `venv/bin/pytest tests/`.
- Ручные регрессии после аудита: 429 на rate-limit, 400 без капчи,
  403 для participant на роль-гейтах, CORS-матрица, маскировка ключей.

---

## 11. Тестовые данные в проде

После полной очистки БД (остался один админ `info@aems.by`) скриптом
`create_test_event_tournament.py` (лежит на сервере в `/tmp/`, копия —
в рабочем каталоге) созданы:

| id | Тип | Название | Даты | Уровень |
|----|-----|----------|------|---------|
| 1 | registration | Тестовое мероприятие: День открытых дверей АЭМС 2026 | рег. 01–20.12.2026, проведение 25.12.2026 | `town` (Городской) |
| 2 | competition | Тестовое соревнование: Кубок АЭМС по робототехнике 2026 | рег. 20.11–01.12.2026, проведение 02–03.12.2026 | `region` (Областной) |

- Номинация «Робототехника: автономный робот» (`olympic`, регламент
  `https://noreglament.by`), судья `judge@aems.by` / `JudgeAems2026!`.
- 8 участников, 4 команды по 2 человека (Альфа/Бета/Гамма/Дельта).
- Турнир **проведён полностью**: групповой этап (1 группа, 6 матчей
  round-robin) + плей-офф (2 полуфинала, финал, матч за 3-е место).
  `get_tournament_status` → `group_stage_finished=true`,
  `play_off_stage_finished=true`; итог: 1. Альфа, 2. Гамма, 3. Бета,
  4. Дельта. Время завершения стадий — `get_finish_time`.
- Скрипт идемпотентен (повторный запуск пропускает уже созданное),
  запуск: `cd /home/www/chships/championships-backend-dev &&
  ./venv/bin/python /tmp/create_test_event_tournament.py`.
- Устаревшие фото мероприятий (старая БД) перенесены в
  `/home/www/chships/backups/event_photos_stale_20261203/`.

---

## 12. Известные ограничения и заметки

- **Alembic в проде не запускается автоматически** — новые таблицы
  создаёт `create_all`; изменения колонок существующих таблиц — вручную.
- **Несоответствие enum уровней мероприятия**: фронт фильтрует и
  создаёт события со значениями `republic/region/district/town/other`
  (`src/const/index.jsx` → `EventFilters`), а бэк-enum `EventLevel` —
  `republic/regional/district/city/other`. Схемы бэка принимают
  `event_level: str` без валидации, поэтому фактически живут значения
  фронта. Мероприятия, созданные через API со значениями бэка
  (`regional`/`city`), **не попадают в публичный список** (фильтр
  `Event.event_level.in_(levels)` их отсекает) и показывают
  «Неизвестно». Лечится либо приведением фронта к бэк-значениям,
  либо (быстро) установкой `event_level` в значения фронта.
- **Баг `third_place_match` в `get_bracket_matches_db`**:
  `min(bracket.matches, key=id).id + 1` указывает на соседний матч, а
  не на матч за 3-е место (реальный — `get_third_place_match`,
  `next_bracket_match_id == None`). В текущей раскладке совпадает
  случайно (финал имеет наименьший id).
- **Неисправленное (вне объёма аудита)**: `create_by_excel` объявлен
  `async` без `await` (Excel-импорт); мёртвый
  `routes/feedback/mail_service.py`; Dependabot — 155 уязвимостей
  (8 critical) в зависимостях.
- **Профиль `dev-portal` (id=1) удалён из БД** — существующие профили:
  `s_nikitko` (id=2, с блоком «Яндекс Музыка»), `e_tarasau` (id=6).
- Turnstile в некоторых окружениях не рендерится (iframe
  challenges.cloudflare.com) — особенность сети, не кода; проверка
  fail-closed работает на бэке.
- Токен Яндекс Музыки хранится открытым текстом в БД (доступ — только
  сервер): это осознанный компромисс — иначе сервер не смог бы ходить
  от имени пользователя. Маскируется в журнале запросов.
- Обложка трека проксируется с allowlist CDN Яндекса; если Яндекс
  сменит хосты — расширить `_COVER_ALLOWED_SUFFIXES` в
  `utils/yandex_music.py`.
- README обоих репозиториев содержит краткие обзоры; этот документ —
  полное описание системы.
