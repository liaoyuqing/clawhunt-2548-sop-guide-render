"""AC4: knowledge documents outside the caller scope are not returned."""
from app.seed import TASK_IDS

TASK = TASK_IDS["t-kb"]


def _titles(client, role="member", org="org-1"):
    resp = client.get(
        f"/api/sop/tasks/{TASK}/guide",
        headers={"X-User-Id": "u1", "X-Org-Id": org, "X-Role": role},
        params={"render_date": "2026-12-02"},
    )
    assert resp.status_code == 200
    return [a["title"] for a in resp.json()["assets"]]


def test_invisible_kb_doc_excluded(client):
    titles = _titles(client)
    assert "标准接待流程" in titles
    assert "他组织内部资料" not in titles
    assert "管理员操作手册" not in titles


def test_visible_kb_doc_returned(client):
    assert "会员经理话术库" in _titles(client)


def test_visibility_filtered_by_current_user(client):
    assert "管理员操作手册" in _titles(client, role="admin")
    assert "管理员操作手册" not in _titles(client, role="member")


def test_cross_org_task_not_found(client):
    resp = client.get(
        f"/api/sop/tasks/{TASK}/guide",
        headers={"X-User-Id": "u9", "X-Org-Id": "org-2", "X-Role": "admin"},
    )
    assert resp.status_code == 404


def test_non_kb_assets_unaffected(client):
    titles = _titles(client)
    assert len([t for t in titles if t]) == 2


def test_all_invisible_gives_empty_list(engine):
    """When every knowledge doc is out of scope the assets list is empty, not 403."""
    from sqlalchemy.orm import sessionmaker
    from fastapi.testclient import TestClient
    from app.main import create_app
    from app.seed import seed
    from app.sop.clients.kb_client import KbClient
    from app.sop.db import create_schema

    create_schema(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with factory() as session:
        seed(session)
    app = create_app(engine=engine, kb=KbClient(documents=()))
    with TestClient(app) as c:
        resp = c.get(f"/api/sop/tasks/{TASK}/guide", params={"render_date": "2026-12-02"})
        assert resp.status_code == 200
        assert resp.json()["assets"] == []

