"""Asset usage statistics keyed by template version and step."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AssetUsageStat


def record_usage(
    db: Session,
    *,
    org_id: str,
    site_id: str,
    template_id: str,
    template_version: str,
    step: str,
    asset_id: str,
    asset_type: str,
) -> None:
    """Increment the usage counter for one asset in one scope."""
    stmt = select(AssetUsageStat).where(
        AssetUsageStat.org_id == org_id,
        AssetUsageStat.template_id == template_id,
        AssetUsageStat.template_version == template_version,
        AssetUsageStat.step == step,
        AssetUsageStat.asset_id == asset_id,
    )
    row = db.execute(stmt).scalar_one_or_none()
    if row is None:
        row = AssetUsageStat(
            org_id=org_id,
            site_id=site_id,
            template_id=template_id,
            template_version=template_version,
            step=step,
            asset_id=asset_id,
            asset_type=asset_type,
            use_count=1,
        )
        db.add(row)
    else:
        row.use_count = row.use_count + 1


def usage_counts(
    db: Session,
    *,
    org_id: str,
    template_id: str | None = None,
    template_version: str | None = None,
    step: str | None = None,
) -> list[AssetUsageStat]:
    stmt = select(AssetUsageStat).where(AssetUsageStat.org_id == org_id)
    if template_id is not None:
        stmt = stmt.where(AssetUsageStat.template_id == template_id)
    if template_version is not None:
        stmt = stmt.where(AssetUsageStat.template_version == template_version)
    if step is not None:
        stmt = stmt.where(AssetUsageStat.step == step)
    stmt = stmt.order_by(AssetUsageStat.template_version, AssetUsageStat.step, AssetUsageStat.asset_id)
    return list(db.execute(stmt).scalars().all())

