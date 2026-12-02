import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import create_app
from app.models import Base
from app.seed import seed


import os

TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")


@pytest.fixture
def engine():
    if TEST_DATABASE_URL:
        # Real database (e.g. PostgreSQL 16) in an isolated schema.
        eng = create_engine(TEST_DATABASE_URL, pool_pre_ping=True)
        Base.metadata.drop_all(eng)
        Base.metadata.create_all(eng)
        yield eng
        Base.metadata.drop_all(eng)
        eng.dispose()
        return
    eng = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(eng)
    yield eng


@pytest.fixture
def seeded_engine(engine):
    Session = sessionmaker(bind=engine, expire_on_commit=False)
    with Session() as s:
        seed(s)
    return engine


@pytest.fixture
def client(seeded_engine):
    app = create_app(db_engine=seeded_engine)
    return TestClient(app)

