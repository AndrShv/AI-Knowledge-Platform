from enum import Enum


class Roles(str, Enum):
    ADMIN = "ADMIN"
    USER = "USER"


class SourceType(str, Enum):
    TG = "TG"
    GITHUB = "GITHUB"
    Google = "Google"


class PostType(str, Enum):
    NEWS = "NEWS"
    EVENT = "EVENT"
    ARTICLE = "ARTICLE"
    REPORT = "REPORT"
    RELEASE = "RELEASE"
    CODE_PATTERN = "CODE_PATTERN"
    JOB = "JOB"
    SPAM = "SPAM"
    OTHER = "OTHER"

