"""Shared pytest fixtures: in-memory SQLite engine + override of `get_db`."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Generator

# Ensure tests use SQLite (no Postgres needed)
os.environ.setdefault("USE_SQLITE", "1")
os.environ.setdefault("SQLITE_DATABASE_URL", "sqlite:///./test_invoice.db")
os.environ.setdefault("ENVIRONMENT", "test")
os.environ.setdefault("AUTO_CREATE_TABLES", "0")

# Make the project root importable
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.deps import get_db
from app.db.database import Base
from app.main import app

TEST_DB_URL = "sqlite:///./test_invoice.db"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False}, future=True)
TestingSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, future=True)


def _override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="session", autouse=True)
def _setup_database() -> Generator[None, None, None]:
    """Recreate the schema once per test session."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    db_file = Path("test_invoice.db")
    if db_file.exists():
        db_file.unlink(missing_ok=True)


@pytest.fixture()
def db_session() -> Generator:
    """Function-scoped DB session that rolls back after each test."""
    connection = engine.connect()
    txn = connection.begin()
    session = TestingSessionLocal(bind=connection)
    try:
        yield session
    finally:
        session.close()
        txn.rollback()
        connection.close()


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    """FastAPI TestClient that uses the test DB."""
    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
