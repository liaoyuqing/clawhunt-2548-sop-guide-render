"""Usage counting: one increment per successfully rendered asset."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.sop.repo.usage_repo import increment, list_counts


def count_render(
    db: Session,
    *,
    org_id: str,
    site_id: str,
    template_id: str,
    template_version: str,
    step_id: str,
    assets: list[tuple[str, str]],
    actor_id: str | None = None,
) -> None:
    """Increment every ``(asset_id, asset_type)`` in ``assets``."""
    for asset_id, asset_type in assets:
        increment(
            db,
            org_id=org_id,
            site_id=site_id,
            template_id=template_id,
            template_version=template_version,
            step_id=step_id,
            asset_id=asset_id,
            asset_type=asset_type,
        )


def load_counts(db: Session, **kwargs):
    """Thin pass-through so the router imports a single module."""
    return list_counts(db, **kwargs)

