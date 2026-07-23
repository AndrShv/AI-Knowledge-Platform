from pydantic.dataclasses import dataclass
from sqlalchemy import UUID

@dataclass
class UserData:
    id: UUID
    email: str
    password: str
    role: str
    created_at: str
    updated_at = str


@dataclass
class WorkplaceData:
    id: UUID
    user_id: UUID
    name: str
    description: str
    created_at: str
    updated_at = str




