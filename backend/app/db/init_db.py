"""Initialize the database schema (used as a fallback to Alembic).

In production, prefer `alembic upgrade head`. This module exists so unit
tests and quick local runs can stand up the schema without migrations.
"""
from __future__ import annotations

from app.core.logging import get_logger
from app.db.database import Base, engine
# Import models so they register with Base.metadata
from app.models import vendor, invoice, line_item, extraction_log  # noqa: F401

logger = get_logger(__name__)


def init_db() -> None:
    logger.info("Creating database tables (if missing)...")
    Base.metadata.create_all(bind=engine)
    logger.info("Database tables ensured.")
