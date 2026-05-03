"""FastAPI dependency providers."""
from __future__ import annotations

from typing import Generator

from sqlalchemy.orm import Session

from app.db.database import get_db as _get_db


def get_db() -> Generator[Session, None, None]:
    """Re-export `get_db` so route modules import from `app.api.deps`."""
    yield from _get_db()
