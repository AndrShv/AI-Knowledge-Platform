import uuid
from sqlalchemy import Enum as SQLEnum, ForeignKey, func, UUID
from sqlalchemy import Column, String
from modules.config.database import Base
from modules.enums.roles import Roles



class DBUser(Base):
    __tablename__ = "users"
    id = Column(UUID(as_uuid=True),
                primary_key=True,
                default=lambda: str(uuid.uuid4())
                )
    name = Column(String, nullable=False)
    email = Column(String,
                   unique=True,
                   index=True,
                   nullable=False)
    password = Column(String,  nullable=False)
    role = Column(String, SQLEnum(Roles), nullable=False)
    created_at = Column(String,
                        server_default=func.now(),
                        nullable=False)
    updated_at = Column(String,onupdate=func.now())

class Workplace(Base):
    __tablename__ = "workplaces"
    id = Column(UUID(as_uuid=True),
                primary_key=True,
                default=lambda:
                str(uuid.uuid4()))
    user_id = Column(UUID(as_uuid=True),
                     ForeignKey("users.id", ondelete="CASCADE"),
                     nullable=False)
    name = Column(String, nullable=False)
    description = Column(String, nullable=False)
    created_at = Column(String,
                        server_default=func.now(),
                        nullable=False)
    updated_at = Column(String,onupdate=func.now())


# 1) Изменяешь Python-класс в models.py
# 2) PYTHONPATH=. alembic revision --autogenerate -m "имя_миграции"(можно без -m... так как просто коммит в файл)
# 3) Запускаешь PYTHONPATH=. alembic upgrade head



