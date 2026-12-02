"""AC2: missing variables keep the placeholder and are listed in missing_vars."""
from app.crm_stub import TASK_MISSING


def test_missing_variables_keep_placeholder(client):
    resp = client.get(
        f"/api/sop/tasks/{TASK_MISSING}/guide",
        params={"render_date": "2026-12-02"},
    )
    assert resp.status_code == 200
    data = resp.json()
    body = data["guide"]["body_html"]
    assert "{联系人}" in body
    assert "{会员经理}" in body
    assert "联系人" in data["missing_vars"]
    assert "会员经理" in data["missing_vars"]
    assert "青藤商贸" in body
    assert "{企业名称}" not in body


def test_missing_vars_deduped_across_assets(client):
    resp = client.get(
        f"/api/sop/tasks/{TASK_MISSING}/guide",
        params={"render_date": "2026-12-02"},
    )
    data = resp.json()
    mv = data["missing_vars"]
    assert len(mv) == len(set(mv))

