"""Database wiring. URL read from environment only (default SQLite regression)."""
from __future__ import annotations

import os

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.models import Base

DEFAULT_SQLITE_URL = "sqlite+pysqlite:///./sop_guide.db"


def database_url() -> str:
    # PG16_URL / DATABASE_URL are read at runtime; no secrets are hard-coded.
    return os.environ.get("PG16_URL") or os.environ.get("DATABASE_URL") or DEFAULT_SQLITE_URL


def create_db_engine(url: str | None = None):
    url = url or database_url()
    kwargs = {}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    else:
        kwargs["pool_pre_ping"] = True
    return create_engine(url, **kwargs)


engine = create_db_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db():
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db(bind_engine=None) -> None:
    Base.metadata.create_all(bind=bind_engine or engine)

