"""HTTP routes for the SOP guide renderer."""
from __future__ import annotations

import uuid
from datetime import date

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.sop.clients.crm_client import CrmStub
from app.sop.clients.kb_client import KbClient
from app.sop.guide.context_loader import build_context
from app.sop.guide.renderer import merge_missing, render_template
from app.sop.guide.usage_counter import count_render, load_counts
from app.sop.models.sop_task import SopAsset, SopTask
from app.sop.schemas.guide import AssetView, GuideView, UsageRow, UsageView

class Caller:
    """The acting user, taken from the request headers."""

    def __init__(self, user_id: str, org_id: str, role: str) -> None:
        self.user_id = user_id
        self.org_id = org_id
        self.role = role


def parse_task_id(raw: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(raw)
    except (ValueError, AttributeError, TypeError):
        return None


def get_caller(
    x_user_id: str = Header(default="user-1"),
    x_org_id: str = Header(default="org-1"),
    x_role: str = Header(default="member"),
) -> Caller:
    return Caller(x_user_id, x_org_id, x_role)


def load_task(db: Session, raw_id: str, org_id: str) -> SopTask:
    """Fetch a live task owned by ``org_id``; anything else is a 404."""
    parsed = parse_task_id(raw_id)
    task = db.get(SopTask, parsed) if parsed is not None else None
    if task is None or task.deleted_at is not None or task.org_id != org_id:
        raise HTTPException(status_code=404, detail={"code": "TASK_NOT_FOUND"})
    return task


def render_assets(
    db: Session,
    task: SopTask,
    context: dict,
    kb: KbClient,
    caller: Caller,
) -> tuple[list[AssetView], list[str]]:
    """Render every asset of the current step, dropping unseen knowledge docs."""
    visible = kb.fetch_visible(caller.org_id, caller.role)
    stmt = (
        select(SopAsset)
        .where(SopAsset.task_id == task.id, SopAsset.step_id == task.step_id)
        .order_by(SopAsset.title)
    )
    views: list[AssetView] = []
    missing: list[str] = []
    counted: list[tuple[str, str]] = []

    for asset in db.execute(stmt).scalars().all():
        if asset.deleted_at is not None:
            continue
        if asset.kind == "kb_doc":
            doc = visible.get(asset.doc_id or "")
            if doc is None:
                continue
            body, title = doc.body, doc.title
        else:
            body, title = asset.body or "", asset.title

        result = render_template(body, context)
        merge_missing(missing, result.missing_vars)
        views.append(
            AssetView(
                asset_id=str(asset.id),
                kind=asset.kind,
                title=title,
                rendered_body=result.body,
                missing_vars=result.missing_vars,
            )
        )
        counted.append((str(asset.id), asset.kind))

    count_render(
        db,
        org_id=task.org_id,
        site_id=task.site_id,
        template_id=task.template_id,
        template_version=task.template_version,
        step_id=task.step_id,
        assets=counted,
        actor_id=caller.user_id,
    )
    return views, missing


def build_router(db_session_factory, crm: CrmStub, kb: KbClient) -> APIRouter:
    """Bind the routes to a session factory and the two client stubs.

    A fresh router per app keeps two apps in one process from sharing routes.
    """
    router = APIRouter(prefix="/api/sop", tags=["sop"])

    def get_db():
        db = db_session_factory()
        try:
            yield db
        finally:
            db.close()

    @router.get("/tasks/{task_id}/guide", response_model=GuideView)
    def get_guide(
        task_id: str,
        render_date: str | None = Query(default=None, description="ISO date pinning the 日期 variable"),
        caller: Caller = Depends(get_caller),
        db: Session = Depends(get_db),
    ) -> GuideView:
        task = load_task(db, task_id, caller.org_id)
        business = crm.fetch_context(str(task.id), caller.user_id)
        pinned = date.fromisoformat(render_date) if render_date else None
        context = build_context(business, pinned)

        guide = render_template(task.guide_body, context)
        missing: list[str] = []
        merge_missing(missing, guide.missing_vars)

        assets, asset_missing = render_assets(db, task, context, kb, caller)
        merge_missing(missing, asset_missing)

        # Build (and therefore validate) the response model *before* committing the
        # usage counters: a render that fails response validation must not leave a
        # phantom count behind. The counters themselves are incremented with a
        # single atomic upsert per asset, so concurrent renders never lose updates.
        view = GuideView(
            task_id=str(task.id),
            step_id=task.step_id,
            guide_text=guide.body,
            assets=assets,
            missing_vars=missing,
        )
        db.commit()
        return view

    @router.get("/tasks/{task_id}/usage", response_model=UsageView)
    def get_usage(
        task_id: str,
        template_version: str | None = Query(default=None),
        step_id: str | None = Query(default=None),
        caller: Caller = Depends(get_caller),
        db: Session = Depends(get_db),
    ) -> UsageView:
        task = load_task(db, task_id, caller.org_id)
        rows = load_counts(
            db,
            org_id=task.org_id,
            template_id=task.template_id,
            template_version=template_version,
            step_id=step_id,
        )
        return UsageView(
            items=[
                UsageRow(
                    template_id=r.template_id,
                    template_version=r.template_version,
                    step_id=r.step_id,
                    asset_id=r.asset_id,
                    asset_type=r.asset_type,
                    use_count=r.use_count,
                )
                for r in rows
            ]
        )

    return router

