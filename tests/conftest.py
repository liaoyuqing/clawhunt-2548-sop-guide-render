"""Fixtures: an isolated database per test and a client bound to it."""
from __future__ import annotations

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import create_app
from app.seed import seed
from app.sop.db import create_schema, make_engine
from app.sop.models.base import Base


def _engine():
    """Real PostgreSQL when ``TEST_DATABASE_URL`` is set, else SQLite memory."""
    url = os.environ.get("TEST_DATABASE_URL")
    if url:
        engine = make_engine(url)
        Base.metadata.drop_all(engine)
        return engine
    return create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )


@pytest.fixture()
def engine():
    eng = _engine()
    create_schema(eng)
    yield eng
    Base.metadata.drop_all(eng)
    eng.dispose()


@pytest.fixture()
def client(engine):
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with factory() as session:
        seed(session)
    app = create_app(engine=engine)
    with TestClient(app) as test_client:
        yield test_client

