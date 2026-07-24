from uuid import UUID

from pydantic import BaseModel, EmailStr


class InfoRequest(BaseModel):
    id: UUID

class InfoResponse(BaseModel):
    id: UUID
    name: str
    email: str
    role: str
    created_at: str


class UpdateUserRequest(BaseModel):
    name: str
    email: EmailStr
    role: str
    password:str

class UpdateUserResponse(BaseModel):
    id: UUID
    name: str
    email: str
    role: str
    created_at: str
    updated_at: str