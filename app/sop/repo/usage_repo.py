"""Persistence for the usage counter.

The increment is a single atomic ``INSERT ... ON CONFLICT DO UPDATE`` statement
on both supported engines (SQLite >= 3.24 and PostgreSQL >= 9.5), so two
concurrent renders of the same asset cannot lose an update: the read-modify-write
loop that would race under concurrent requests is deliberately avoided.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.sop.models.base import utcnow
from app.sop.models.sop_asset_usage import SopAssetUsage

_CONFLICT_COLS = ("org_id", "template_version", "step_id", "asset_id")


def increment(
    db: Session,
    *,
    org_id: str,
    site_id: str,
    template_id: str,
    template_version: str,
    step_id: str,
    asset_id: str,
    asset_type: str,
) -> None:
    """Add one to the counter atomically, creating the row on first use."""
    values = dict(
        org_id=org_id,
        site_id=site_id,
        template_id=template_id,
        template_version=template_version,
        step_id=step_id,
        asset_id=asset_id,
        asset_type=asset_type,
        use_count=1,
    )
    table = SopAssetUsage.__table__
    dialect = db.get_bind().dialect.name
    insert = pg_insert if dialect == "postgresql" else sqlite_insert
    stmt = insert(SopAssetUsage).values(**values)
    stmt = stmt.on_conflict_do_update(
        index_elements=list(_CONFLICT_COLS),
        set_={
            "use_count": table.c.use_count + 1,
            "updated_at": utcnow(),
        },
    )
    db.execute(stmt)


def list_counts(
    db: Session,
    *,
    org_id: str,
    template_id: str | None = None,
    template_version: str | None = None,
    step_id: str | None = None,
) -> list[SopAssetUsage]:
    stmt = select(SopAssetUsage).where(SopAssetUsage.org_id == org_id, SopAssetUsage.deleted_at.is_(None))
    if template_id is not None:
        stmt = stmt.where(SopAssetUsage.template_id == template_id)
    if template_version is not None:
        stmt = stmt.where(SopAssetUsage.template_version == template_version)
    if step_id is not None:
        stmt = stmt.where(SopAssetUsage.step_id == step_id)
    stmt = stmt.order_by(SopAssetUsage.template_version, SopAssetUsage.step_id, SopAssetUsage.asset_id)
    return list(db.execute(stmt).scalars().all())
