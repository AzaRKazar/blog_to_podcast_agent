"""
FastAPI application entrypoint.

Responsibilities:
  - Create DB tables on startup (fine for SQLite + a learning project;
    a real production app would use Alembic migrations instead)
  - Configure CORS so the Next.js frontend (different origin) can call us
  - Mount the audio_generations folder so generated files are downloadable
  - Register the /jobs and /ws/jobs routes
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import settings
from app.database import Base, engine
from app.routers import jobs

# Create all tables that don't exist yet. Safe to call on every startup;
# it won't touch tables that already exist.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Blog to Podcast Agent API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.frontend_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve generated audio files at GET /audio/<filename>
app.mount("/audio", StaticFiles(directory="audio_generations"), name="audio")

app.include_router(jobs.router)


@app.get("/health")
def health_check():
    """Simple endpoint for the frontend (or you) to verify the API is up."""
    return {"status": "ok"}
