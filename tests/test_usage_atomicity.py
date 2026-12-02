"""The usage counter must not lose increments under concurrent renders."""
from __future__ import annotations

import threading

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from app.sop.db import create_schema
from app.sop.repo.usage_repo import increment, list_counts


def _file_engine(tmp_path):
    url = f"sqlite+pysqlite:///{tmp_path}/usage.db"
    engine = create_engine(url, connect_args={"check_same_thread": False, "timeout": 30})
    create_schema(engine)
    return engine


def _inc(factory, times):
    for _ in range(times):
        with factory() as session:
            increment(
                session,
                org_id="org-1",
                site_id="site-1",
                template_id="tpl-1",
                template_version="v1",
                step_id="greeting",
                asset_id="asset-x",
                asset_type="script",
            )
            session.commit()


def test_sequential_increments_are_one_row(tmp_path):
    engine = _file_engine(tmp_path)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    _inc(factory, 20)
    with factory() as session:
        rows = list_counts(session, org_id="org-1")
    assert len(rows) == 1
    assert rows[0].use_count == 20
    engine.dispose()


def test_concurrent_increments_lose_nothing(tmp_path):
    engine = _file_engine(tmp_path)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    threads = [threading.Thread(target=_inc, args=(factory, 5)) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    with factory() as session:
        rows = list_counts(session, org_id="org-1")
    assert len(rows) == 1
    assert rows[0].use_count == 40
    engine.dispose()
