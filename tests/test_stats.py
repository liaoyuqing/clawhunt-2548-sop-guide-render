"""Usage statistics: counter per template version and step."""
from app.crm_stub import TASK_ALL_VARS


def test_usage_increments_per_render(client):
    url = f"/api/sop/tasks/{TASK_ALL_VARS}/guide"
    r1 = client.get(url, params={"render_date": "2026-12-02"})
    r2 = client.get(url, params={"render_date": "2026-12-02"})
    assert r1.status_code == 200 and r2.status_code == 200

    usage = client.get(f"/api/sop/tasks/{TASK_ALL_VARS}/usage").json()["items"]
    assert usage, "usage rows expected"
    for item in usage:
        assert item["template_version"] == "v1"
        assert item["step"] == "greeting"
        assert item["use_count"] == 2

