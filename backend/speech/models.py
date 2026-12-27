"""Database tables."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import DateTime, Index, Numeric
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    type_annotation_map = {datetime: DateTime(timezone=True)}


class Transcription(Base):
    """Only counts how much is used. The recording and the text are never saved."""

    __tablename__ = "transcriptions"
    __table_args__ = (Index("transcriptions_user", "user_id", "created_at"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID]
    seconds: Mapped[Decimal | None] = mapped_column(Numeric(7, 2))
    created_at: Mapped[datetime]
