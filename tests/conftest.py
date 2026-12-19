"""Pytest fixtures providing isolated in-memory/temp SQLite DBs."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Ensure unit tests never accidentally hit external cloud keys unless explicitly tested
os.environ.setdefault("ALLOW_UNAUTHENTICATED_LOCAL", "true")

from backend.database import Base  # noqa: E402
from monitoring.detector import reset_detection_state  # noqa: E402


@pytest.fixture()
def test_db(tmp_path):
    db_file = tmp_path / "test_inframind.db"
    engine = create_engine(f"sqlite:///{db_file.as_posix()}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)
    reset_detection_state()
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
