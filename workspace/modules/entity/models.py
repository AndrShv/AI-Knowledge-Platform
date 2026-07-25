import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import ForeignKey, func, UUID, DateTime, Boolean, Enum, Text, String
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column, relationship

from modules.config.database import Base
from modules.enums.enums import Roles, SourceType, PostType


class DBUser(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=func.gen_random_uuid()
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), index=True, unique=True, nullable=False)
    password: Mapped[str] = mapped_column(String(255), nullable=False)

    role: Mapped[Roles] = mapped_column(
        Enum(Roles, native_enum=False), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), onupdate=func.now()
    )


class DBSource(Base):
    __tablename__ = "sources"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=func.gen_random_uuid()
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    tg_channel_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    tg_channel_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    source_type: Mapped[SourceType] = mapped_column(
        Enum(SourceType, native_enum=False), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean, server_default="true", default=True, nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), onupdate=func.now()
    )

    posts: Mapped[list["DBPost"]] = relationship(back_populates="source", cascade="all, delete-orphan")


class DBPost(Base):
    __tablename__ = "posts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=func.gen_random_uuid()
    )
    source_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sources.id", ondelete="CASCADE"), index=True, nullable=False
    )

    external_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, index=True)
    title: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    posted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), onupdate=func.now()
    )

    source: Mapped["DBSource"] = relationship(back_populates="posts")
    insight: Mapped[Optional["DBPostInsight"]] = relationship(
        back_populates="post",
        uselist=False,
        cascade="all, delete-orphan"
    )


class DBPostInsight(Base):
    __tablename__ = "post_insights"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, server_default=func.gen_random_uuid()
    )
    post_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("posts.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    post_type: Mapped[PostType] = mapped_column(
        Enum(PostType, native_enum=False), nullable=False
    )
    summary: Mapped[str] = mapped_column(Text, nullable=False)

    tech_tags: Mapped[list[str]] = mapped_column(
        ARRAY(String), server_default="{}", default=list, nullable=False
    )
    code_snippets: Mapped[list[str]] = mapped_column(
        ARRAY(Text), server_default="{}", default=list, nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), onupdate=func.now()
    )

    post: Mapped["DBPost"] = relationship(back_populates="insight")

# 1) Изменяешь Python-класс в models.py
# 2) PYTHONPATH=. alembic -c workspace/alembic.ini revision --autogenerate -m "add_sources_posts_and_insights"
# 3) Запускаешь PYTHONPATH=. alembic -c workspace/alembic.ini upgrade head



