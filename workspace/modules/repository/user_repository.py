from typing import Optional
from uuid import UUID
from sqlalchemy import select
from sqlalchemy.orm import Session
from modules.entity.models import DBUser


class UserRepository:
    def __init__(self, db: Session):
        self.db = db


    def get_user_by_email(self, email: str) -> Optional[DBUser]:
        return self.db.scalars(
            select(DBUser).where(DBUser.email == email)
        ).first()


    def get_user_by_id(self, user_id: UUID) -> Optional[DBUser]:
        return self.db.scalars(
            select(DBUser).where(DBUser.id == user_id)
        ).first()

    def get_all_users(self) -> list[DBUser]:
        return list(self.db.scalars(select(DBUser)).all())


    def create_user(self, user: DBUser) -> DBUser:
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def update_user(self, user: DBUser) -> DBUser:
        self.db.commit()
        self.db.refresh(user)
        return user

    def delete(self, user: DBUser) -> None:
        self.db.delete(user)
        self.db.commit()