from uuid import UUID

from pydantic import BaseModel


class InfoRequest(BaseModel):
    id: UUID

class InfoResponse(BaseModel):
    id: UUID
    name: str
    email: str
    role: str
    created_at: str