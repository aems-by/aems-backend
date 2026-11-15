from enum import Enum


class FileSavePath(str, Enum):
    IMG = "static/images"
    DOC = "static/files"
