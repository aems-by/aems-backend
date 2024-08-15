from enum import Enum


class FileExtensions(list[str], Enum):
    IMG = ["png", "jpg", "jpeg"]
    DOC = ["doc", "docx", "pdf"]
