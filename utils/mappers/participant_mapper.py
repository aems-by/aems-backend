from typing import Type, TypeVar
from fastapi import HTTPException
import json
from pydantic import ValidationError, BaseModel
from starlette import status

__invalid_json = "invalid json"

T = TypeVar("T", bound=BaseModel)

def str_to_schema(data: str, schema_class: Type[T]) -> T:
    try:
        schema_instance: T = schema_class(**json.loads(data))
    except (json.JSONDecodeError, ValidationError) as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"{__invalid_json}"
        )
    return schema_instance
