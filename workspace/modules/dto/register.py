from uuid import UUID

from pydantic import BaseModel, EmailStr
from modules.enums.enums import Roles


class RegisterRequest(BaseModel):
    name: str
    email: EmailStr
    password: str

class RegisterResponse(BaseModel):
    id: UUID
    name: str
    email: str
    role: Roles = Roles.USER

