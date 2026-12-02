"""FastAPI application for the SOP guide variable-render endpoint.

GET /api/sop/tasks/{id}/guide
    Returns the current step guide plus related assets. Template/script assets
    have their five variables filled from the CRM business context (stub);
    missing variables keep their placeholder and are listed in ``missing_vars``.
    Values are HTML-escaped (variable-level escaping, see renderer.py). kb_doc
    assets are filtered by the current user's visibility scope.
GET /api/sop/tasks/{id}/usage
    Returns per (template_version, step, asset) usage counters.
"""
from __future__ import annotations

import uuid
from datetime import date
from typing import Iterator

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.crm_stub import CrmStub
from app.db import create_db_engine, init_db
from app.kb_stub import KbStub
from app.models import SopAsset, SopTask
from app.renderer import render_template
from app.schemas import GuideBlock, GuideResponse, RenderedAsset, UsageResponse, UsageStatItem
from app.stats import record_usage, usage_counts


class CurrentUser:
    def __init__(self, user_id: str, org_id: str, role: str) -> None:
        self.user_id = user_id
        self.org_id = org_id
        self.role = role


def build_context(enterprise, contact, activity, manager, date_str):
    """Map the five known variables; missing values stay None -> placeholder kept."""
    return {
        "企业名称": enterprise,
        "联系人": contact,
        "活动名": activity,
        "会员经理": manager,
        "日期": date_str,
    }


def _parse_task_id(task_id: str) -> uuid.UUID | None:
    try:
        return uuid.UUID(task_id)
    except (ValueError, AttributeError, TypeError):
        return None


def create_app(db_engine=None, crm: CrmStub | None = None, kb: KbStub | None = None) -> FastAPI:
    engine = db_engine or create_db_engine()
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    crm = crm or CrmStub()
    kb = kb or KbStub()

    from contextlib import asynccontextmanager

    @asynccontextmanager
    async def lifespan(_app):
        init_db(engine)
        yield

    app = FastAPI(title="SOP Guide Render", version="1.0.0", lifespan=lifespan)

    def get_db() -> Iterator[Session]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    def get_current_user(
        x_user_id: str = Header(default="user-1"),
        x_org_id: str = Header(default="org-1"),
        x_role: str = Header(default="member"),
    ) -> CurrentUser:
        return CurrentUser(x_user_id, x_org_id, x_role)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/sop/tasks/{task_id}/guide", response_model=GuideResponse)
    def get_guide(
        task_id: str,
        render_date: str | None = Query(default=None, description="ISO date, e.g. 2026-12-02"),
        user: CurrentUser = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> GuideResponse:
        parsed = _parse_task_id(task_id)
        task = db.get(SopTask, parsed) if parsed is not None else None
        if task is None or task.deleted_at is not None:
            raise HTTPException(status_code=404, detail="task not found")
        if task.org_id != user.org_id:
            # Task belongs to another org -> not visible.
            raise HTTPException(status_code=404, detail="task not found")

        biz = crm.get_business_context(str(task.id), user)
        date_str = render_date or date.today().isoformat()
        context = build_context(
            biz.enterprise_name if biz else None,
            biz.contact_name if biz else None,
            biz.activity_name if biz else None,
            biz.member_manager_name if biz else None,
            date_str,
        )

        guide_html, guide_missing = render_template(task.guide_body, context)
        missing_order: list[str] = []

        def merge(names: list[str]) -> None:
            for n in names:
                if n not in missing_order:
                    missing_order.append(n)

        merge(guide_missing)

        visible_doc_ids = {d.doc_id for d in kb.list_visible_docs(user)}

        stmt = (
            select(SopAsset)
            .where(SopAsset.task_id == task.id, SopAsset.step == task.current_step)
            .order_by(SopAsset.title)
        )
        assets = list(db.execute(stmt).scalars().all())

        rendered_assets: list[RenderedAsset] = []
        for asset in assets:
            if asset.deleted_at is not None:
                continue
            if asset.asset_type == "kb_doc":
                if asset.kb_doc_id is None or asset.kb_doc_id not in visible_doc_ids:
                    # Out of visibility scope -> do not return.
                    continue
                doc = kb.get_doc(asset.kb_doc_id)
                body = doc.body if doc else (asset.body or "")
                title = doc.title if doc else asset.title
            else:
                body = asset.body or ""
                title = asset.title

            html, asset_missing = render_template(body, context)
            merge(asset_missing)
            rendered_assets.append(
                RenderedAsset(
                    asset_id=str(asset.id),
                    asset_type=asset.asset_type,
                    title=title,
                    body_html=html,
                    missing_vars=asset_missing,
                )
            )
            record_usage(
                db,
                org_id=task.org_id,
                site_id=task.site_id,
                template_id=task.template_id,
                template_version=asset.template_version,
                step=asset.step,
                asset_id=str(asset.id),
                asset_type=asset.asset_type,
            )
        db.commit()

        return GuideResponse(
            task_id=str(task.id),
            org_id=task.org_id,
            current_step=task.current_step,
            template_id=task.template_id,
            template_version=task.template_version,
            guide=GuideBlock(title=task.guide_title, body_html=guide_html),
            assets=rendered_assets,
            missing_vars=missing_order,
        )

    @app.get("/api/sop/tasks/{task_id}/usage", response_model=UsageResponse)
    def get_usage(
        task_id: str,
        template_version: str | None = Query(default=None),
        step: str | None = Query(default=None),
        user: CurrentUser = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> UsageResponse:
        parsed = _parse_task_id(task_id)
        task = db.get(SopTask, parsed) if parsed is not None else None
        if task is None or task.deleted_at is not None or task.org_id != user.org_id:
            raise HTTPException(status_code=404, detail="task not found")
        rows = usage_counts(
            db,
            org_id=task.org_id,
            template_id=task.template_id,
            template_version=template_version,
            step=step,
        )
        return UsageResponse(
            items=[
                UsageStatItem(
                    template_id=r.template_id,
                    template_version=r.template_version,
                    step=r.step,
                    asset_id=r.asset_id,
                    asset_type=r.asset_type,
                    use_count=r.use_count,
                )
                for r in rows
            ]
        )

    return app


app = create_app()


