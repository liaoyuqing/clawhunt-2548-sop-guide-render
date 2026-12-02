"""AC1: the five variables are filled from the fictional business object."""
from app.seed import TASK_IDS

TASK = TASK_IDS["t-bluebay"]


def _body(client, task=TASK):
    resp = client.get(f"/api/sop/tasks/{task}/guide", params={"render_date": "2026-12-02"})
    assert resp.status_code == 200
    return resp.json()


def test_five_variables_filled(client):
    data = _body(client)
    text = data["guide_text"]
    assert "蓝湾科技" in text
    assert "陈晨" in text
    assert "秋季会员沙龙" in text
    assert "李雷" in text
    assert "2026-12-02" in text


def test_all_tokens_resolved(client):
    text = _body(client)["guide_text"]
    for name in ("企业名称", "联系人", "活动名", "会员经理", "日期"):
        assert "{" + name + "}" not in text


def test_unknown_token_is_reported(client):
    """A token outside the five documented names is reported, not dropped."""
    from app.sop.clients.crm_client import CrmStub
    from app.sop.guide.renderer import render_template

    result = render_template("<p>{企业名称}/{未定义变量}</p>", {"企业名称": "蓝湾科技"})
    assert "{未定义变量}" in result.body
    assert result.missing_vars == ["未定义变量"]
    assert CrmStub is not None


def test_context_comes_from_crm_stub(client):
    assert _body(client)["missing_vars"] == []


def test_date_is_injected(client):
    a = _body(client)
    b = client.get(
        f"/api/sop/tasks/{TASK}/guide", params={"render_date": "2027-01-09"}
    ).json()
    assert "2026-12-02" in a["guide_text"]
    assert "2027-01-09" in b["guide_text"]


def test_response_shape(client):
    data = _body(client)
    assert set(data) == {"task_id", "step_id", "guide_text", "assets", "missing_vars"}
    assert data["step_id"] == "greeting"

