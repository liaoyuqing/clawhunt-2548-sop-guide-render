"""AC4: kb_doc assets outside the current user visibility scope are dropped."""
from app.crm_stub import TASK_KB


def _titles(data):
    return [a["title"] for a in data["assets"]]


def test_visibility_filter(client):
    resp = client.get(
        f"/api/sop/tasks/{TASK_KB}/guide",
        headers={"X-User-Id": "u1", "X-Org-Id": "org-1", "X-Role": "member"},
    )
    assert resp.status_code == 200
    data = resp.json()
    titles = _titles(data)
    assert "标准接待流程" in titles
    assert "会员经理话术库" in titles
    assert "他组织内部资料" not in titles
    assert "管理员操作手册" not in titles


def test_admin_sees_role_doc_but_not_cross_org(client):
    resp = client.get(
        f"/api/sop/tasks/{TASK_KB}/guide",
        headers={"X-User-Id": "u2", "X-Org-Id": "org-1", "X-Role": "admin"},
    )
    data = resp.json()
    titles = _titles(data)
    assert "管理员操作手册" in titles
    assert "他组织内部资料" not in titles

