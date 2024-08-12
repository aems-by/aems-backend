from enum import Enum


class NominationEventType(str, Enum):
    time = "time"
    criteria = "criteria"
    group = "group"
    olympic = "olympic"
