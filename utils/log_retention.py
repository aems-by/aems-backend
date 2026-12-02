"""Ретеншн журнала запросов (таблицы requests/responses) и replay-скриптов.

Журнал включён в продакшене (settings.debug == "False", см.
logging_middleware в main.py): каждая запись — это строка в requests и
в responses плюс (при ошибках) файл в generated_code/code/. Без чистки
таблицы и каталог росли бы неограниченно и рано или поздно заполнили
диск, поэтому раз в сутки удаляются записи старше RETENTION_DAYS.
"""

import asyncio
import logging
import time
from pathlib import Path

logger = logging.getLogger(__name__)

RETENTION_DAYS = 7
_CLEANUP_INTERVAL_SECONDS = 24 * 60 * 60
_REPLAY_DIR = Path("generated_code/code")


def cleanup_once() -> None:
    """Удаляет записи журнала и replay-скрипты старше RETENTION_DAYS."""
    # timestamp хранится строкой вида str(time.time()) — сравнение
    # лексикографическое корректно: все значения одного разряда
    cutoff = str(time.time() - RETENTION_DAYS * 86400)

    from db.database import SessionLocal
    from db.models.requests import Request as RequestLog
    from db.models.responses import Response as ResponseLog

    try:
        with SessionLocal() as db:
            # сначала responses: у них FK responses.request_id → requests,
            # пока ссылки есть — удалить requests не получится
            deleted_responses = (
                db.query(ResponseLog)
                .filter(ResponseLog.timestamp < cutoff)
                .delete(synchronize_session=False)
            )
            deleted_requests = (
                db.query(RequestLog)
                .filter(RequestLog.timestamp < cutoff)
                .delete(synchronize_session=False)
            )
            db.commit()
        logger.info(
            "log retention: удалено requests=%s responses=%s",
            deleted_requests,
            deleted_responses,
        )
    except Exception:  # noqa: BLE001 — чистка не должна ронять приложение
        logger.warning("log retention: ошибка очистки журнала", exc_info=True)

    if _REPLAY_DIR.is_dir():
        limit = time.time() - RETENTION_DAYS * 86400
        for path in _REPLAY_DIR.glob("*.py"):
            try:
                if path.stat().st_mtime < limit:
                    path.unlink()
            except OSError:
                continue


async def log_retention_loop() -> None:
    """Цикл для задачи старта приложения: сразу и далее раз в сутки."""
    while True:
        cleanup_once()
        await asyncio.sleep(_CLEANUP_INTERVAL_SECONDS)
