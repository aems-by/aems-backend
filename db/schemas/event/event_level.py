from enum import Enum


class EventLevel(str, Enum):
    republic = "republic"
    regional = "regional"
    district = "district"
    city = "city"
    other = "other"
