"""AC1: all five variables filled from the fictional CRM business object."""
from app.crm_stub import TASK_ALL_VARS


def test_all_five_variables_filled(client):
    resp = client.get(
        f"/api/sop/tasks/{TASK_ALL_VARS}/guide",
        params={"render_date": "2026-12-02"},
    )
    assert resp.status_code == 200
    data = resp.json()
    body = data["guide"]["body_html"]
    assert "蓝湾科技" in body
    assert "陈晨" in body
    assert "秋季会员沙龙" in body
    assert "李雷" in body
    assert "2026-12-02" in body
    for name in ("企业名称", "联系人", "活动名", "会员经理", "日期"):
        assert "{" + name + "}" not in body
    assert data["missing_vars"] == []

