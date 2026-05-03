"""SQLAlchemy engine, session factory and Base declarative class.

The engine is selected dynamically:
- PostgreSQL when DATABASE_URL points to Postgres (default for Docker).
- SQLite as a local fallback (used by tests and lightweight dev).
"""
from __future__ import annotations

from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings


def _build_engine() -> Engine:
    url = settings.SQLITE_DATABASE_URL if settings.USE_SQLITE else settings.DATABASE_URL
    connect_args: dict = {}
    if url.startswith("sqlite"):
        # Required for SQLite when used from multiple threads (e.g. TestClient).
        connect_args["check_same_thread"] = False
    return create_engine(url, pool_pre_ping=True, future=True, connect_args=connect_args)


engine: Engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


class Base(DeclarativeBase):
    """Single declarative base shared by every ORM model."""


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
