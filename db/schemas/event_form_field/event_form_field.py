from pydantic import BaseModel, field_validator


class EventFormFieldCreateSchema(BaseModel):
    """Новое/изменённое поле формы регистрации на мероприятие."""

    event_id: int
    key: str | None = None
    label: str
    hint: str = ""
    field_type: str = "text"
    required: bool = False
    options: str = ""
    sort_order: int = 0

    class Config:
        from_attributes = True

    @field_validator("field_type")
    @classmethod
    def validate_field_type(cls, value: str) -> str:
        allowed = {
            "text",
            "textarea",
            "number",
            "date",
            "select",
            "checkbox",
            "file",
            "phone",
        }
        if value not in allowed:
            raise ValueError(f"field_type must be one of {sorted(allowed)}")
        return value

    @field_validator("label")
    @classmethod
    def validate_label(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("label must not be empty")
        if len(value) > 255:
            raise ValueError("label is too long")
        return value


class EventFieldsOrderSchema(BaseModel):
    """Новый порядок полей формы: id полей в том порядке, в котором
    они должны идти (системные поля всегда первыми)."""

    event_id: int
    field_ids: list[int]


class EventFormFieldGetSchema(BaseModel):
    id: int
    event_id: int
    key: str
    label: str
    hint: str | None = ""
    field_type: str
    required: bool
    options: str | None = ""
    sort_order: int
    is_system: bool

    class Config:
        from_attributes = True
