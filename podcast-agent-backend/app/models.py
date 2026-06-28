"""
Database models (SQLAlchemy ORM).

This is what's actually stored on disk. Compare with app/schemas.py, which
defines what the API exposes over HTTP — they're related but not identical
on purpose (e.g. we may never want to expose internal fields like
`error_traceback` to the frontend).
"""

import enum
import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, DateTime, Enum, Text
from sqlalchemy.orm import Mapped

from app.database import Base
from app.voices import DEFAULT_VOICE_ID


class JobStatus(str, enum.Enum):
    PENDING = "pending"
    SCRAPING = "scraping"
    SUMMARIZING = "summarizing"
    GENERATING_AUDIO = "generating_audio"
    DONE = "done"
    FAILED = "failed"


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[str] = Column(
        String, primary_key=True, default=lambda: str(uuid.uuid4())
    )
    url: Mapped[str] = Column(String, nullable=False)
    voice_id: Mapped[str] = Column(String, nullable=False, default=DEFAULT_VOICE_ID)
    status: Mapped[JobStatus] = Column(
        Enum(JobStatus), nullable=False, default=JobStatus.PENDING
    )

    summary_text: Mapped[str | None] = Column(Text, nullable=True)
    audio_filename: Mapped[str | None] = Column(String, nullable=True)
    error_message: Mapped[str | None] = Column(Text, nullable=True)

    created_at: Mapped[datetime] = Column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
