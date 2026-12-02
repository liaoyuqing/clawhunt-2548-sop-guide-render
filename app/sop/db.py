"""Database wiring. The URL comes from the environment only."""
from __future__ import annotations

import os
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker

from app.sop.models.base import Base
import app.sop.models.sop_asset_usage  # noqa: F401  (register tables)
import app.sop.models.sop_task  # noqa: F401


def database_url() -> str:
    """Connection URL: ``PG16_URL`` then ``DATABASE_URL`` then a local file."""
    for name in ("PG16_URL", "DATABASE_URL"):
        value = os.environ.get(name)
        if value:
            return value
    return "sqlite+pysqlite:///./sop_guide.db"


def make_engine(url: str | None = None) -> Engine:
    target = url or database_url()
    kwargs = {"pool_pre_ping": True}
    if target.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    return create_engine(target, **kwargs)


def make_session_factory(engine: Engine):
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def create_schema(engine: Engine) -> None:
    Base.metadata.create_all(engine)

