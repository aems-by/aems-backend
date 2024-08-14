from enum import Enum


class FileExtensions(str, Enum):
    IMG = ["png", "jpg", "jpeg"]
    DOC = ["doc", "docx"]
