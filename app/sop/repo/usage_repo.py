"""Persistence for the usage counter."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.sop.models.sop_asset_usage import SopAssetUsage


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
) -> SopAssetUsage:
    """Add one to the counter, creating the row on first use."""
    stmt = select(SopAssetUsage).where(
        SopAssetUsage.org_id == org_id,
        SopAssetUsage.template_version == template_version,
        SopAssetUsage.step_id == step_id,
        SopAssetUsage.asset_id == asset_id,
    )
    row = db.execute(stmt).scalar_one_or_none()
    if row is None:
        row = SopAssetUsage(
            org_id=org_id,
            site_id=site_id,
            template_id=template_id,
            template_version=template_version,
            step_id=step_id,
            asset_id=asset_id,
            asset_type=asset_type,
            use_count=1,
        )
        db.add(row)
    else:
        row.use_count = row.use_count + 1
    db.flush()
    return row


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

