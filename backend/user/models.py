"""Database tables."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, Index, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    type_annotation_map = {datetime: DateTime(timezone=True)}


class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(unique=True)  # Always lower case
    password_hash: Mapped[str]
    name: Mapped[str]
    consent_at: Mapped[datetime]
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())


class LoginSession(Base):
    """One row for each device on which a user is logged in."""

    __tablename__ = "sessions"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(unique=True)  # Never the token itself
    expires_at: Mapped[datetime]


class LoginAttempt(Base):
    """Used to stop password guessing and mass registration."""

    __tablename__ = "login_attempts"
    __table_args__ = (Index("login_attempts_ip", "ip", "created_at"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    action: Mapped[str]  # login or register
    email: Mapped[str]
    ip: Mapped[str]
    created_at: Mapped[datetime]
