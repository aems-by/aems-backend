"""Регистрация на мероприятии (событие без компетенций).

Два блока:
  * манифест формы (поля) — CRUD для организатора, публичное чтение;
  * заявки — публичный приём (гость, без создания Participant) и
    управление для организатора/администратора.
"""

import io
import json
import re
import uuid
from datetime import datetime

from fastapi import BackgroundTasks, HTTPException, Request
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from sqlalchemy.orm import Session
from starlette import status

from config import get_settings
from utils.ip_access import has_foreign_access
from db.crud.event.event import get_published_registration_events_db
from db.crud.user.user import get_user_by_id_db
from db.crud.event_form_field.event_form_field import (
    create_field_db,
    delete_field_db,
    get_event_by_id_db as get_event_for_field_db,
    get_field_by_id_db,
    get_fields_by_event_db,
    update_field_db,
)
from db.crud.event_registration.event_registration import (
    count_registrations_db,
    create_registration_db,
    delete_registration_db,
    get_event_by_id_db,
    get_registration_by_email_ci_db,
    get_registration_by_id_db,
    get_registration_db,
    get_registrations_by_event_db,
    set_registration_status_db,
)
from db.models.event import Event
from db.models.event_form_field import EventFormField
from db.models.event_registration import EventRegistration
from db.schemas.event_form_field.event_form_field import (
    EventFieldsOrderSchema,
    EventFormFieldCreateSchema,
    EventFormFieldGetSchema,
)
from db.schemas.event_registration.event_registration import (
    EventRegistrationCreateSchema,
    EventRegistrationGetSchema,
)
from managers.event import EventManager
from managers.feedback_manager import FeedbackManager
from managers.mail_manager import MailManager
from managers.token import TokenManager
from managers.webhook_manager import WebhookManager
from utils.captcha import verify_turnstile

settings = get_settings()

# подписи статусов для выгрузки в Excel
REGISTRATION_STATUS_LABELS = {
    "new": "Новая",
    "confirmed": "Подтверждена",
    "rejected": "Отклонена",
    "cancelled": "Отменена участником",
}

# все допустимые статусы заявки: фильтры списков, выгрузка и смена статуса
VALID_REGISTRATION_STATUSES = frozenset(REGISTRATION_STATUS_LABELS)

# --- «украшенная» выгрузка в Excel: оформление ----------------------------
# фирменная гамма AEMS (тёмно-синий), зебра и рамки таблицы заявок
EXPORT_BRAND = "1F3864"       # шапка: тёмно-синий фон
EXPORT_BRAND_LIGHT = "EAF0F8" # фон подписей блока мероприятия
EXPORT_ZEBRA = "F5F8FC"       # чередование строк данных
EXPORT_LINE = "C9D3E0"        # цвет рамок
EXPORT_STATUS_STYLES = {      # статус заявки → (заливка, цвет текста)
    "new": ("DDEBF7", "1F4E79"),
    "confirmed": ("E2EFDA", "375623"),
    "rejected": ("FCE4E4", "9C0006"),
    "cancelled": ("FFF2CC", "7F6000"),
}
EXPORT_EVENT_LEVEL_LABELS = {
    "republic": "Республиканский",
    "regional": "Областной",
    "district": "Районный",
    "city": "Городской",
    "other": "Другой",
}
EXPORT_EVENT_TYPE_LABELS = {
    "competition": "Соревнование",
    "registration": "Регистрация",
}

# Системные поля создаются при создании мероприятия и всегда идут первыми.
SYSTEM_FIELDS = (
    {"key": "last_name", "label": "Фамилия", "field_type": "text", "required": True},
    {"key": "first_name", "label": "Имя", "field_type": "text", "required": True},
    {"key": "third_name", "label": "Отчество", "field_type": "text", "required": False},
    {"key": "email", "label": "Электронная почта", "field_type": "text", "required": True},
)

CUSTOM_KEY_RE = re.compile(r"^[a-z][a-z0-9_]{0,49}$")


class EventRegistrationService:
    def __init__(self, db: Session):
        self.__db = db
        self.__token_manager = TokenManager(db)
        self.__event_manager = EventManager(db)

    # --- манифест формы --------------------------------------------------

    def list_fields(self, event_id: int) -> list[dict]:
        self.__get_event_or_404(event_id)
        fields = get_fields_by_event_db(self.__db, event_id)
        return [EventFormFieldGetSchema.model_validate(f).model_dump() for f in fields]

    def create_field(
        self, response, token: str, data: EventFormFieldCreateSchema, request: Request
    ) -> dict:
        event_db = self.__get_event_or_404(data.event_id)
        self.__check_owner(response, token, event_db, request)

        if data.field_type == EventFormField.TYPE_SELECT and not data.options.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "options are required for select"},
            )

        key = (data.key or "").strip() or self.__slugify(data.label)
        if not CUSTOM_KEY_RE.match(key):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "invalid field key"},
            )

        existing = {f.key for f in get_fields_by_event_db(self.__db, event_db.id)}
        if key in existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": "field key already exists"},
            )

        next_order = max(
            (f.sort_order for f in get_fields_by_event_db(self.__db, event_db.id)),
            default=len(SYSTEM_FIELDS) - 1,
        ) + 1

        field_db = EventFormField(
            event_id=event_db.id,
            key=key,
            label=data.label,
            hint=data.hint or "",
            field_type=data.field_type,
            required=data.required,
            options=self.__normalize_options(data.field_type, data.options),
            sort_order=next_order,
            is_system=False,
        )
        created = create_field_db(self.__db, field_db)
        return EventFormFieldGetSchema.model_validate(created).model_dump()

    def update_field(
        self,
        response,
        token: str,
        data: EventFormFieldCreateSchema,
        field_id: int,
        request: Request,
    ) -> dict:
        field_db = get_field_by_id_db(self.__db, field_id)
        if not field_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "field not found"},
            )
        event_db = self.__get_event_or_404(field_db.event_id)
        self.__check_owner(response, token, event_db, request)

        # системные поля: разрешаем только подсказку и обязательность
        if field_db.is_system:
            field_db.hint = data.hint or field_db.hint
            field_db.required = data.required
        else:
            if data.field_type == EventFormField.TYPE_SELECT and not (
                data.options or ""
            ).strip():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={"error": "options are required for select"},
                )
            field_db.label = data.label
            field_db.hint = data.hint or ""
            field_db.field_type = data.field_type
            field_db.required = data.required
            field_db.options = self.__normalize_options(
                data.field_type, data.options
            )

        updated = update_field_db(self.__db, field_db)
        return EventFormFieldGetSchema.model_validate(updated).model_dump()

    def delete_field(
        self, response, token: str, field_id: int, request: Request
    ) -> dict:
        field_db = get_field_by_id_db(self.__db, field_id)
        if not field_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "field not found"},
            )
        event_db = self.__get_event_or_404(field_db.event_id)
        self.__check_owner(response, token, event_db, request)

        if field_db.is_system:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "system field cannot be deleted"},
            )

        delete_field_db(self.__db, field_db)
        return {"message": "field deleted"}

    def reorder_fields(
        self, response, token: str, data: EventFieldsOrderSchema, request: Request
    ) -> list[dict]:
        """Меняет порядок кастомных полей формы.

        Системные поля (Фамилия/Имя/Отчество/Почта) всегда идут первыми —
        их порядок не меняется, в запросе участвуют только кастомные.
        """
        event_db = self.__get_event_or_404(data.event_id)
        self.__check_owner(response, token, event_db, request)

        fields = get_fields_by_event_db(self.__db, event_db.id)
        by_id = {field.id: field for field in fields}
        requested = list(dict.fromkeys(data.field_ids))

        if any(field_id not in by_id for field_id in requested):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "unknown field id"},
            )
        if any(by_id[field_id].is_system for field_id in requested):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "system fields order cannot be changed"},
            )

        custom_ids = {field.id for field in fields if not field.is_system}
        if set(requested) != custom_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "field order must contain all custom fields"},
            )

        ordered = sorted(
            (field for field in fields if field.is_system),
            key=lambda field: field.sort_order,
        ) + [by_id[field_id] for field_id in requested]

        for index, field in enumerate(ordered):
            field.sort_order = index
        self.__db.commit()

        return [
            EventFormFieldGetSchema.model_validate(field).model_dump()
            for field in ordered
        ]

    # --- заявки ----------------------------------------------------------

    def list_registrations(
        self,
        response,
        token: str,
        event_id: int,
        reg_status: str | None,
        request: Request,
    ) -> list[dict]:
        event_db = self.__get_event_or_404(event_id)
        self.__check_owner(response, token, event_db, request)

        if reg_status and reg_status not in VALID_REGISTRATION_STATUSES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "invalid status"},
            )

        registrations = get_registrations_by_event_db(
            self.__db, event_db.id, reg_status
        )
        return [
            self.__serialize_registration(registration)
            for registration in registrations
        ]

    def export_registrations(
        self,
        response,
        token: str,
        event_id: int,
        reg_status: str | list[str] | None,
        field_keys: list[str] | None = None,
        decorate: bool = False,
        request: Request | None = None,
    ) -> bytes:
        """XLSX со списком заявок.

        Системные колонки (ФИО, почта, статус, дата создания) всегда в
        выгрузке; доп. поля формы — по списку field_keys (None = все).
        reg_status: один статус, список статусов, None/пусто = подтверждённые.
        decorate: True — «украшенная» выгрузка: шапка с данными мероприятия
        над таблицей заявок, фирменное оформление (заливки, рамки, фильтр).
        """
        event_db = self.__get_event_or_404(event_id)
        self.__check_owner(response, token, event_db, request)

        # нормализуем фильтр статусов: строка, список, None → список
        if reg_status is None:
            statuses = [EventRegistration.STATUS_CONFIRMED]
        elif isinstance(reg_status, str):
            statuses = [reg_status] if reg_status else []
        else:
            statuses = [s for s in reg_status if s]

        if "all" in statuses:
            statuses = []  # пустой список = все заявки
        for value in statuses:
            if value not in VALID_REGISTRATION_STATUSES:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={"error": "invalid status"},
                )

        all_fields = sorted(
            # почта уже идёт отдельной колонкой
            [
                field
                for field in get_fields_by_event_db(self.__db, event_id)
                if field.key != "email"
            ],
            key=lambda field: field.sort_order,
        )
        # системные поля формы (Фамилия/Имя/Отчество) — всегда в выгрузке;
        # доп. — по списку field_keys (None = все), порядок по sort_order
        system_fields = [f for f in all_fields if f.is_system]
        custom_fields = [f for f in all_fields if not f.is_system]
        if field_keys is None:
            custom = custom_fields
        else:
            wanted = set(field_keys)
            custom = [f for f in custom_fields if f.key in wanted]
        fields = system_fields + custom

        registrations = get_registrations_by_event_db(
            self.__db, event_db.id, statuses or None
        )

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Заявки"

        headers = [
            "ФИО",
            "Электронная почта",
            "Статус заявки",
            "Дата создания",
        ] + [field.label for field in fields]
        # согласие на обработку ПД — системный столбец в конце выгрузки
        # (согласие с правилами портала в выгрузку не выносится)
        headers.append("Согласие на обработку ПД")

        # «украшенная» выгрузка — сверху блок с данными мероприятия
        if decorate:
            self.__append_event_header(sheet, event_db, len(headers), registrations)

        sheet.append(headers)
        header_row = sheet.max_row
        status_rows: dict[int, str] = {}
        for cell in sheet[header_row]:
            if decorate:
                cell.font = Font(bold=True, color="FFFFFF", size=11)
                cell.fill = PatternFill("solid", fgColor=EXPORT_BRAND)
                cell.alignment = Alignment(
                    horizontal="center", vertical="center", wrap_text=True
                )
            else:
                cell.font = Font(bold=True)

        thin = Side(style="thin", color=EXPORT_LINE)

        for registration in registrations:
            try:
                answers = json.loads(registration.answers or "{}")
            except (ValueError, TypeError):
                answers = {}

            created_at = registration.created_at
            row = [
                registration.full_name or "",
                registration.email or "",
                REGISTRATION_STATUS_LABELS.get(
                    registration.status, registration.status
                ),
                created_at.strftime("%d.%m.%Y %H:%M") if created_at else "",
            ]
            for field in fields:
                row.append(
                    self.__export_answer(field, answers.get(field.key, ""))
                )
            row.append(
                "Да" if registration.personal_data_consent else "Нет"
            )
            sheet.append(row)
            if decorate:
                status_rows[sheet.max_row] = registration.status

        if decorate:
            last_row = sheet.max_row
            last_col = get_column_letter(sheet.max_column)
            for row_index in range(header_row + 1, last_row + 1):
                # зебра + рамки
                zebra = (row_index - header_row) % 2 == 0
                for column in range(1, sheet.max_column + 1):
                    cell = sheet.cell(row=row_index, column=column)
                    cell.border = Border(
                        left=thin, right=thin, top=thin, bottom=thin
                    )
                    cell.alignment = Alignment(vertical="center")
                    if zebra:
                        cell.fill = PatternFill("solid", fgColor=EXPORT_ZEBRA)
                # статус заявки — цветным бейджем
                status = status_rows.get(row_index)
                if status in EXPORT_STATUS_STYLES:
                    fill, color = EXPORT_STATUS_STYLES[status]
                    status_cell = sheet.cell(row=row_index, column=3)
                    status_cell.fill = PatternFill("solid", fgColor=fill)
                    status_cell.font = Font(bold=True, color=color)
            for column in range(1, sheet.max_column + 1):
                sheet.cell(row=header_row, column=column).border = Border(
                    left=thin, right=thin, top=thin, bottom=thin
                )
            sheet.row_dimensions[header_row].height = 30
            sheet.auto_filter.ref = f"A{header_row}:{last_col}{last_row}"
            # закрепляем шапку (блок мероприятия + заголовки таблицы)
            sheet.freeze_panes = f"A{header_row + 1}"

        # ширина колонок — по самому длинному значению (максимум 60);
        # считаем только по таблице заявок (блок мероприятия — выше шапки)
        for index in range(1, sheet.max_column + 1):
            width = max(
                (
                    len(
                        str(
                            sheet.cell(row=row, column=index).value or ""
                        )
                    )
                    for row in range(header_row, sheet.max_row + 1)
                ),
                default=0,
            )
            sheet.column_dimensions[
                get_column_letter(index)
            ].width = min(max(width + 2, 12), 60)

        buffer = io.BytesIO()
        workbook.save(buffer)
        return buffer.getvalue()

    @staticmethod
    def __export_answer(field: EventFormField, value) -> str:
        if field.field_type == EventFormField.TYPE_CHECKBOX:
            labels = [
                line.strip()
                for line in (field.options or "").split("\n")
                if line.strip()
            ]
            text = "" if value is None else str(value).strip()
            yes = text.lower() in {"true", "1", "yes", "да", "da"}
            if not text:
                return labels[1] if len(labels) > 1 else "Нет"
            if yes:
                return labels[0] if labels else "Да"
            return labels[1] if len(labels) > 1 else "Нет"
        if value is None:
            return ""
        return str(value)

    # --- «украшенная» выгрузка: блок с данными мероприятия ----------------

    def __append_event_header(
        self, sheet, event_db, column_count: int, registrations
    ) -> None:
        """Красивая шапка выгрузки: название мероприятия + реквизиты.

        Пишется НАД таблицей заявок; возвращает номер строки шапки таблицы
        не нужен — вызывающий код берёт sheet.max_row после append.
        """
        last = get_column_letter(column_count)
        line = Side(style="thin", color=EXPORT_LINE)
        border = Border(left=line, right=line, top=line, bottom=line)

        def merged(text, font, fill=None, height=None, alignment=None):
            sheet.append([text] + [None] * (column_count - 1))
            row = sheet.max_row
            sheet.merge_cells(f"A{row}:{last}{row}")
            for column in range(1, column_count + 1):
                cell = sheet.cell(row=row, column=column)
                cell.border = border
                if fill:
                    cell.fill = PatternFill("solid", fgColor=fill)
            first = sheet.cell(row=row, column=1)
            first.font = font
            first.alignment = alignment or Alignment(
                vertical="center", indent=1
            )
            if height:
                sheet.row_dimensions[row].height = height

        def info(label: str, value: str):
            sheet.append([label, value] + [None] * (column_count - 2))
            row = sheet.max_row
            if column_count > 2:
                sheet.merge_cells(f"B{row}:{last}{row}")
            for column in range(1, column_count + 1):
                sheet.cell(row=row, column=column).border = border
            label_cell = sheet.cell(row=row, column=1)
            label_cell.font = Font(bold=True, size=10, color=EXPORT_BRAND)
            label_cell.fill = PatternFill(
                "solid", fgColor=EXPORT_BRAND_LIGHT
            )
            label_cell.alignment = Alignment(vertical="center", indent=1)
            value_cell = sheet.cell(row=row, column=2)
            value_cell.font = Font(size=10, color="333333")
            value_cell.alignment = Alignment(vertical="center", indent=1)
            sheet.row_dimensions[row].height = 18

        # название мероприятия — крупно и на фирменном фоне
        merged(
            event_db.name,
            Font(bold=True, size=16, color="FFFFFF"),
            fill=EXPORT_BRAND,
            height=34,
            alignment=Alignment(
                vertical="center", horizontal="left", indent=1
            ),
        )
        # подпись выгрузки
        merged(
            f"Заявки на участие · сформировано {datetime.now():%d.%m.%Y %H:%M}",
            Font(italic=True, size=10, color="5A6B82"),
            height=17,
        )

        statuses_summary = " · ".join(
            f"{REGISTRATION_STATUS_LABELS.get(code)}: {count}"
            for code in ("confirmed", "new", "rejected", "cancelled")
            if (count := sum(1 for r in registrations if r.status == code))
        )

        info("Место проведения", event_db.event_place or "—")
        info(
            "Проведение",
            self.__date_range(
                event_db.holding_start_date, event_db.holding_finish_date
            ),
        )
        info(
            "Регистрация",
            self.__date_range(
                event_db.registration_start_date,
                event_db.registration_finish_date,
            ),
        )
        info(
            "Уровень",
            EXPORT_EVENT_LEVEL_LABELS.get(
                event_db.event_level, event_db.event_level or "—"
            ),
        )
        info(
            "Тип мероприятия",
            EXPORT_EVENT_TYPE_LABELS.get(
                event_db.event_type, event_db.event_type or "—"
            ),
        )
        info("Организатор", self.__event_owner_label(event_db))
        total = str(len(registrations))
        if statuses_summary:
            total = f"{total} ({statuses_summary})"
        info("Всего заявок", total)

        # разделитель перед таблицей
        sheet.append([None] * column_count)
        sheet.row_dimensions[sheet.max_row].height = 8

    @staticmethod
    def __date_range(start, finish) -> str:
        start = (start or "").strip()
        finish = (finish or "").strip()
        if start and finish:
            return f"{start} — {finish}"
        return start or finish or "—"

    def __event_owner_label(self, event_db) -> str:
        owner_db = get_user_by_id_db(self.__db, event_db.owner_id)
        if not owner_db:
            return "—"
        name = " ".join(
            part
            for part in (
                owner_db.first_name,
                owner_db.second_name,
                owner_db.third_name,
            )
            if part
        )
        email = owner_db.email or ""
        if name and email:
            return f"{name} ({email})"
        return name or email or "—"

    async def set_status(
        self,
        response,
        token: str,
        registration_id: int,
        reg_status: str,
        background_tasks: BackgroundTasks,
        request: Request,
    ) -> dict:
        registration_db = get_registration_by_id_db(self.__db, registration_id)
        if not registration_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "registration not found"},
            )
        event_db = self.__get_event_or_404(registration_db.event_id)
        self.__check_owner(response, token, event_db, request)

        return await self.change_status(
            registration_db, event_db, reg_status, background_tasks
        )

    async def change_status(
        self,
        registration_db: EventRegistration,
        event_db: Event,
        reg_status: str,
        background_tasks: BackgroundTasks,
    ) -> dict:
        """Ядро смены статуса (без проверки владельца) — используется
        организатором и открытым API по API-ключу."""
        if reg_status not in VALID_REGISTRATION_STATUSES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "invalid status"},
            )

        previous_status = registration_db.status
        updated = set_registration_status_db(self.__db, registration_db, reg_status)

        # вебхук организатора: статус заявки изменился
        if reg_status != previous_status:
            WebhookManager(self.__db).dispatch(
                event_db.owner_id,
                "registration.status_changed",
                self.__serialize_registration(updated),
                background_tasks,
            )

        # письмо гостю о решении организатора (подтверждение / отказ)
        if (
            reg_status in {
                EventRegistration.STATUS_CONFIRMED,
                EventRegistration.STATUS_REJECTED,
            }
            and reg_status != previous_status
        ):
            await self.__notify_status(
                event_db,
                updated,
                background_tasks,
            )

        return self.__serialize_registration(updated)

    async def cancel_by_participant(
        self,
        event_id: int,
        email: str,
        background_tasks: BackgroundTasks,
    ) -> dict:
        """Отмена заявки самим участником со страницы проверки регистрации.

        Публичный endpoint (без входа): подтверждение личности — знание
        почты, к которой привязана заявка (тот же ключ, что и у проверки
        статуса). Отменить можно заявку в статусе «новая» или
        «подтверждена»; отклонённые и уже отменённые — нет.
        """
        event_db = get_event_by_id_db(self.__db, event_id)
        if not event_db or event_db.event_type != "registration":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "event not found"},
            )

        registration_db = get_registration_by_email_ci_db(
            self.__db, event_db.id, email or ""
        )
        if not registration_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "registration not found"},
            )

        if registration_db.status not in {
            EventRegistration.STATUS_NEW,
            EventRegistration.STATUS_CONFIRMED,
        }:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": "registration cannot be cancelled"},
            )

        # ядро смены статуса: валидация, вебхук организатору, письмо гостю
        return await self.change_status(
            registration_db,
            event_db,
            EventRegistration.STATUS_CANCELLED,
            background_tasks,
        )

    def delete_registration(
        self, response, token: str, registration_id: int, request: Request
    ) -> dict:
        registration_db = get_registration_by_id_db(self.__db, registration_id)
        if not registration_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "registration not found"},
            )
        event_db = self.__get_event_or_404(registration_db.event_id)
        self.__check_owner(response, token, event_db, request)

        delete_registration_db(self.__db, registration_db)
        return {"message": "registration deleted"}

    # --- служебное -------------------------------------------------------

    def seed_system_fields(self, event_id: int) -> None:
        """Системные поля ФИО/почта создаются вместе с мероприятием."""
        for order, spec in enumerate(SYSTEM_FIELDS):
            create_field_db(
                self.__db,
                EventFormField(
                    event_id=event_id,
                    key=spec["key"],
                    label=spec["label"],
                    hint="",
                    field_type=spec["field_type"],
                    required=spec["required"],
                    options="",
                    sort_order=order,
                    is_system=True,
                ),
            )

    def validate_answers(
        self, event_id: int, answers: dict[str, str | bool | None]
    ) -> dict[str, str]:
        """Проверяет ответы по манифесту и возвращает нормализованный словарь.

        Системные поля (Фамилия/Имя/Отчество) тоже попадают в результат —
        из них собирается full_name; электронная почта приходит отдельным
        полем схемы.
        """
        fields = {
            field.key: field for field in get_fields_by_event_db(self.__db, event_id)
        }
        normalized: dict[str, str] = {}

        for key, value in (answers or {}).items():
            if key not in fields or key == "email":
                # молча игнорируем чужие ключи (манифест мог измениться)
                continue
            field = fields[key]
            normalized[key] = self.__normalize_value(field, value)

        # обязательные поля: кастомные и системные (кроме почты — она в схеме)
        for key, field in fields.items():
            if not field.required or key == "email":
                continue
            if not normalized.get(key):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={"error": f"field '{field.label}' is required"},
                )

        return normalized

    def check_capacity(self, event_db: Event) -> None:
        if event_db.capacity_limit is None:
            return
        taken = count_registrations_db(self.__db, event_db.id)
        if taken >= event_db.capacity_limit:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": "no seats left"},
            )

    async def register(
        self,
        request: Request,
        event_id: int,
        data: EventRegistrationCreateSchema,
        background_tasks: BackgroundTasks,
    ) -> dict:
        """Публичный приём заявки: гость, Participant не создаётся."""
        event_db = get_event_by_id_db(self.__db, event_id)
        if not event_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "event not found"},
            )
        if event_db.event_type != "registration":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "event does not accept registrations"},
            )
        if not event_db.published:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "event is not published"},
            )

        verify_turnstile(
            data.captcha_token, request, expected_action="event_register"
        )

        # публичная форма: оба согласия обязательны (обработка ПД и
        # правила портала) — иначе заявку не принимаем
        if not data.personal_data_consent or not data.portal_rules_consent:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": "consents are required"},
            )

        return await self.create_registration(
            event_db, data, background_tasks
        )

    async def create_registration(
        self,
        event_db: Event,
        data: EventRegistrationCreateSchema,
        background_tasks: BackgroundTasks,
    ) -> dict:
        """Ядро приёма заявки (без капчи) — используется публичной
        формой и открытым API по API-ключу организатора."""
        # дубликат почты на этом мероприятии
        if get_registration_db(self.__db, event_db.id, data.email):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"error": "already registered"},
            )

        self.check_capacity(event_db)
        normalized = self.validate_answers(event_db.id, data.answers)

        # поля ФИО собираем из ответов на системные поля
        full_name = self.__build_full_name(data, normalized)

        status_value = (
            EventRegistration.STATUS_CONFIRMED
            if event_db.registration_mode == "auto"
            else EventRegistration.STATUS_NEW
        )

        registration_db = create_registration_db(
            self.__db,
            event_id=event_db.id,
            full_name=full_name,
            email=data.email,
            answers=json.dumps(normalized, ensure_ascii=False),
            status=status_value,
            personal_data_consent=bool(data.personal_data_consent),
            portal_rules_consent=bool(data.portal_rules_consent),
        )

        # письмо гостю: подтверждение (auto) или «заявка на рассмотрении»
        await self.__notify_received(
            event_db,
            registration_db,
            status_value == EventRegistration.STATUS_CONFIRMED,
            background_tasks,
        )

        # вебхук организатора: пришла новая заявка
        WebhookManager(self.__db).dispatch(
            event_db.owner_id,
            "registration.created",
            self.__serialize_registration(registration_db),
            background_tasks,
        )

        return self.__serialize_registration(registration_db)

    # --- уведомления -----------------------------------------------------

    async def __notify_received(
        self,
        event_db: Event,
        registration_db: EventRegistration,
        auto: bool,
        background_tasks: BackgroundTasks,
    ) -> None:
        """Письмо гостю сразу после отправки заявки."""
        feedback_manager = FeedbackManager()
        body = feedback_manager.form_event_registration_received(
            event_name=event_db.name,
            full_name=registration_db.full_name,
            email=registration_db.email,
            auto=auto,
        )
        await MailManager().send_general_msg(
            settings.mail_user_sender,
            [registration_db.email],
            feedback_manager.subject,
            body,
            background_tasks,
        )

    async def __notify_status(
        self,
        event_db: Event,
        registration_db: EventRegistration,
        background_tasks: BackgroundTasks,
    ) -> None:
        """Письмо гостю после решения организатора по заявке."""
        feedback_manager = FeedbackManager()
        body = feedback_manager.form_event_registration_status(
            event_name=event_db.name,
            full_name=registration_db.full_name,
            email=registration_db.email,
            confirmed=registration_db.status == EventRegistration.STATUS_CONFIRMED,
        )
        await MailManager().send_general_msg(
            settings.mail_user_sender,
            [registration_db.email],
            feedback_manager.subject,
            body,
            background_tasks,
        )

    # --- публичная проверка (без входа) ----------------------------------

    def public_events(self) -> list[dict]:
        """Опубликованные мероприятия с открытой регистрацией — для
        выпадающего списка на странице «Проверка регистрации»."""
        events = get_published_registration_events_db(self.__db)
        return [
            {
                "id": event.id,
                "name": event.name,
                "event_place": event.event_place,
                "holding_start_date": event.holding_start_date,
                "holding_finish_date": event.holding_finish_date,
            }
            for event in events
        ]

    def check_status(self, event_id: int, email: str) -> dict:
        """Статус заявки по почте: подана/подтверждена/отклонена.

        Публичный endpoint без авторизации — только existence + статус,
        без ответов формы; почта ищется без учёта регистрация.
        """
        event_db = get_event_by_id_db(self.__db, event_id)
        if not event_db or event_db.event_type != "registration":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "event not found"},
            )

        registration_db = get_registration_by_email_ci_db(
            self.__db, event_db.id, email or ""
        )
        if not registration_db:
            return {"found": False, "event_name": event_db.name}

        return {
            "found": True,
            "event_name": event_db.name,
            "status": registration_db.status,
            "full_name": registration_db.full_name,
            "created_at": (
                registration_db.created_at.isoformat()
                if registration_db.created_at
                else None
            ),
            "updated_at": (
                registration_db.updated_at.isoformat()
                if registration_db.updated_at
                else None
            ),
        }

    # --- приватное -------------------------------------------------------

    def __get_event_or_404(self, event_id: int) -> Event:
        event_db = get_event_for_field_db(self.__db, event_id)
        if not event_db:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"error": "event not found"},
            )
        return event_db

    def __check_owner(
        self, response, token: str, event_db: Event, request: Request
    ) -> None:
        decoded_token = self.__token_manager.decode_token(token, response)
        # admin управляет чужим мероприятием только с адреса
        # полного доступа (201.58.181.127)
        self.__event_manager.raise_exception_if_not_owner_or_admin(
            event_db,
            decoded_token.user_id,
            decoded_token.role,
            has_foreign_access(request, decoded_token.role),
        )

    def __build_full_name(
        self,
        data: EventRegistrationCreateSchema,
        normalized: dict[str, str],
    ) -> str:
        parts = [
            str(normalized.get(key, "") or "").strip()
            for key in ("last_name", "first_name", "third_name")
        ]
        full_name = " ".join(part for part in parts if part)
        return full_name or " ".join(data.full_name.split())

    @staticmethod
    def __normalize_options(field_type: str, options: str | None) -> str:
        """Список (select) хранит все варианты; поле «Да/Нет» — только две
        подписи вариантов (первая — «да», вторая — «нет»)."""
        text = options or ""
        if field_type != EventFormField.TYPE_CHECKBOX:
            return text
        lines = [line.strip() for line in text.split("\n") if line.strip()]
        return "\n".join(lines[:2])

    @staticmethod
    def __normalize_value(field: EventFormField, value) -> str:
        if field.field_type == EventFormField.TYPE_CHECKBOX:
            return "true" if value in (True, "true", "1", 1) else ""
        if value is None:
            return ""
        text = str(value).strip()
        if field.field_type == EventFormField.TYPE_PHONE:
            # принимаем 80XXXXXXXXX / 375XXXXXXXXX, пробелы, скобки, «+»
            digits = re.sub(r"\D", "", text)
            if not re.fullmatch(r"(80|375)\d{9}", digits):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={
                        "error": (
                            f"'{field.label}' must be a phone number: "
                            "80XXXXXXXXX or 375XXXXXXXXX"
                        )
                    },
                )
            return digits
        if field.field_type == EventFormField.TYPE_SELECT and field.options:
            allowed = [option.strip() for option in field.options.split("\n") if option.strip()]
            if text and text not in allowed:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={"error": f"invalid option for '{field.label}'"},
                )
        if field.field_type == EventFormField.TYPE_NUMBER and text:
            try:
                float(text.replace(",", "."))
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail={"error": f"'{field.label}' must be a number"},
                )
        if len(text) > 3000:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={"error": f"'{field.label}' is too long"},
            )
        return text

    @staticmethod
    def __slugify(label: str) -> str:
        slug = re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")
        return f"{slug}_{uuid.uuid4().hex[:6]}" if slug else f"field_{uuid.uuid4().hex[:6]}"

    @staticmethod
    def __serialize_registration(registration: EventRegistration) -> dict:
        schema = EventRegistrationGetSchema.model_validate(registration)
        data = schema.model_dump()
        try:
            data["answers"] = json.loads(registration.answers or "{}")
        except (ValueError, TypeError):
            data["answers"] = {}
        data["created_at"] = (
            registration.created_at.isoformat() if registration.created_at else None
        )
        data["updated_at"] = (
            registration.updated_at.isoformat() if registration.updated_at else None
        )
        return data
