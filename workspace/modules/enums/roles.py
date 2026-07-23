from enum import Enum


class Roles(str, Enum):
    ADMIN = "ADMIN"
    USER = "USER"