"""
Database engine and session management.

We use SQLAlchemy's "declarative" style with a session-per-request pattern:
each incoming API request gets its own DB session via the get_db() dependency
below, and the session is closed automatically when the request finishes.
This avoids sharing one connection across concurrent requests, which would
cause subtle bugs under load.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

from app.config import settings

# check_same_thread=False is SQLite-specific: by default SQLite only allows
# the thread that created a connection to use it. FastAPI can handle a
# request on a different thread than the one that opened the connection,
# so we relax that restriction. This is safe here because we still use a
# new session per request.
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """
    FastAPI dependency that yields a DB session and guarantees it's closed
    afterward, even if the request raises an exception.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
