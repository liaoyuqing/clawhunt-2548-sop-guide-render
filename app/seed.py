"""Deterministic seed data (all fictional). Used by tests and the demo script."""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.crm_stub import TASK_ALL_VARS, TASK_KB, TASK_MISSING, TASK_XSS
from app.models import SopAsset, SopTask


def _task(task_id, *, org_id, step, version, title, body, tpl="tpl-sop-01"):
    return SopTask(
        id=uuid.UUID(task_id),
        org_id=org_id,
        site_id="site-1",
        title="会员接待 SOP",
        current_step=step,
        template_id=tpl,
        template_version=version,
        guide_title=title,
        guide_body=body,
    )


def _asset(task_id, *, org_id, step, asset_type, title, body=None, kb_doc_id=None, version="v1"):
    return SopAsset(
        task_id=uuid.UUID(task_id),
        org_id=org_id,
        site_id="site-1",
        step=step,
        asset_type=asset_type,
        title=title,
        body=body,
        kb_doc_id=kb_doc_id,
        template_version=version,
    )


def seed(session: Session) -> None:
    # Insert tasks first and flush so the FK on sop_assets.task_id is satisfied
    # on databases that enforce it (PostgreSQL 16).
    session.add_all([
        _task(
            TASK_ALL_VARS, org_id="org-1", step="greeting", version="v1",
            title="开场问候指引",
            body="<h2>步骤：开场问候</h2><p>接待{企业名称}的{联系人}，活动：{活动名}，负责人：{会员经理}，日期：{日期}。</p>",
        ),
        _task(
            TASK_MISSING, org_id="org-1", step="greeting", version="v2",
            title="开场指引",
            body="<p>企业：{企业名称}，联系人：{联系人}，经理：{会员经理}</p>",
        ),
        _task(
            TASK_XSS, org_id="org-1", step="greeting", version="v1",
            title="开场指引",
            body="<p>企业：{企业名称}，联系人：{联系人}</p>",
        ),
        _task(
            TASK_KB, org_id="org-1", step="knowledge", version="v1",
            title="知识检索指引",
            body="<h2>步骤：查阅知识库</h2><p>为{企业名称}准备资料。</p>",
        ),
    ])
    session.flush()

    session.add_all([
        _asset(TASK_ALL_VARS, org_id="org-1", step="greeting", asset_type="script",
               title="开场话术", body="<p>您好{联系人}，欢迎参加{活动名}。</p>"),
        _asset(TASK_ALL_VARS, org_id="org-1", step="greeting", asset_type="template",
               title="欢迎邮件模板", body="<p>{企业名称}：诚邀您于{日期}出席。</p>"),
        _asset(TASK_MISSING, org_id="org-1", step="greeting", asset_type="script",
               title="话术A", body="<p>请联系{联系人}，负责人{会员经理}。</p>", version="v2"),
        _asset(TASK_XSS, org_id="org-1", step="greeting", asset_type="script",
               title="话术X", body="<p>联系人：{联系人}</p>"),
        _asset(TASK_KB, org_id="org-1", step="knowledge", asset_type="kb_doc",
               title="标准接待流程", kb_doc_id="doc-a"),
        _asset(TASK_KB, org_id="org-1", step="knowledge", asset_type="kb_doc",
               title="他组织内部资料", kb_doc_id="doc-b"),
        _asset(TASK_KB, org_id="org-1", step="knowledge", asset_type="kb_doc",
               title="管理员操作手册", kb_doc_id="doc-c"),
        _asset(TASK_KB, org_id="org-1", step="knowledge", asset_type="kb_doc",
               title="会员经理话术库", kb_doc_id="doc-d"),
    ])
    session.commit()

