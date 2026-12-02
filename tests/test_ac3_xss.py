"""AC3: hostile values in variables are HTML-escaped."""
from app.crm_stub import TASK_XSS


def test_script_tag_escaped(client):
    resp = client.get(f"/api/sop/tasks/{TASK_XSS}/guide", params={"render_date": "2026-12-02"})
    assert resp.status_code == 200
    data = resp.json()
    body = data["guide"]["body_html"]
    assert "<script" not in body
    assert "&lt;script&gt;" in body
    assert "<img" not in body
    assert body.startswith("<p>") and body.endswith("</p>")


def test_asset_script_escaped(client):
    resp = client.get(f"/api/sop/tasks/{TASK_XSS}/guide", params={"render_date": "2026-12-02"})
    data = resp.json()
    for asset in data["assets"]:
        assert "<script" not in asset["body_html"]
        assert "<img" not in asset["body_html"]

