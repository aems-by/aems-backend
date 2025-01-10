from enum import Enum


class FileSizeLimitBytes(int, Enum):
    IMG_limit = 134217728   # 128 МБ
    DOC_limit = 536870912   # 512 МБ
    MAIL_limit = 536870912  # 512 МБ
