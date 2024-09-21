from enum import Enum


class FileSizeLimitBytes(int, Enum):
    IMG_limit = 134217728
    DOC_limit = 536870912
    MAIL_limit = 500000000
