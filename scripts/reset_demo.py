"""Reset local SQLite database for a clean hackathon demonstration."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.database import Base, engine, init_db  # noqa: E402
from monitoring.detector import reset_detection_state  # noqa: E402


def reset_clean_demo() -> None:
    Base.metadata.drop_all(bind=engine)
    init_db(engine)
    reset_detection_state()
    print("Local SQLite database reset cleanly for a fresh demonstration.")


if __name__ == "__main__":
    reset_clean_demo()
