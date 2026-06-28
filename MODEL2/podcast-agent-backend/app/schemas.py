"""
Pydantic schemas — the shape of data crossing the HTTP boundary.

Why separate from models.py: the DB model is free to have internal fields
or change its storage representation without breaking the API contract,
and vice versa. FastAPI also uses these schemas to auto-generate the
interactive API docs at /docs.
"""

from datetime import datetime
from pydantic import BaseModel, HttpUrl
from app.voices import DEFAULT_VOICE_ID
from app.models import JobStatus


class JobCreateRequest(BaseModel):
    """What the frontend sends to create a new job."""
    url: HttpUrl
    voice_id: str = DEFAULT_VOICE_ID


class JobCreateResponse(BaseModel):
    """What we return immediately after creating a job."""
    job_id: str
    status: JobStatus


class JobResponse(BaseModel):
    """Full job state, used by GET /jobs/{id} and pushed over WebSocket."""
    job_id: str
    url: str
    status: JobStatus
    voice_id: str
    summary_text: str | None = None
    audio_url: str | None = None
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True  # allows building this directly from a Job ORM object


class JobListItem(BaseModel):
    """Slimmer shape for the history list - no summary text, keeps the
    list endpoint lightweight."""
    job_id: str
    url: str
    status: JobStatus
    audio_url: str | None = None
    created_at: datetime

    class Config:
        from_attributes = True