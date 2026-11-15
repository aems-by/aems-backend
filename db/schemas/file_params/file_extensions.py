from enum import Enum


class FileExtensions(list[str], Enum):
    IMG = ["png", "jpg", "jpeg"]
    DOC = ["doc", "docx", "pdf"]
    ARCHIVE = ["zip", "rar", "tar", "7zip"]
    VIDEO = ["mp4", "avi", "mov", "mkv", "mpeg"]
