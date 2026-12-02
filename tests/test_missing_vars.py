"""AC2: missing variables keep the token and are listed in missing_vars."""
from app.seed import TASK_IDS

TASK = TASK_IDS["t-missing"]


def _data(client):
    resp = client.get(f"/api/sop/tasks/{TASK}/guide", params={"render_date": "2026-12-02"})
    assert resp.status_code == 200
    return resp.json()


def test_missing_variable_keeps_token(client):
    assert "{联系人}" in _data(client)["guide_text"]


def test_missing_variable_listed(client):
    assert "联系人" in _data(client)["missing_vars"]


def test_missing_not_filled_with_empty_string(client):
    """The slot after the label still holds the token, not a blank gap."""
    text = _data(client)["guide_text"]
    assert "联系人：{联系人}，" in text
    assert "联系人：，" not in text


def test_missing_not_filled_with_default(client):
    text = _data(client)["guide_text"]
    assert "未知" not in text
    assert "{会员经理}" in text


def test_all_missing_listed(client):
    missing = _data(client)["missing_vars"]
    assert "联系人" in missing
    assert "会员经理" in missing
    assert len(missing) == len(set(missing))


def test_no_missing_means_empty_list(client):
    full = TASK_IDS["t-bluebay"]
    resp = client.get(f"/api/sop/tasks/{full}/guide", params={"render_date": "2026-12-02"})
    assert resp.json()["missing_vars"] == []

