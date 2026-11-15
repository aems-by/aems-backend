import re

from pydantic import BaseModel, EmailStr, validator, field_validator


class UserFullNameSchema(BaseModel):
    id: int
    first_name: str
    second_name: str
    third_name: str

    class Config:
        from_attributes = True
