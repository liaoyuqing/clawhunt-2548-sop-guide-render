"""Usage statistics: one counter per template version, step and asset."""
from app.seed import TASK_IDS

TASK = TASK_IDS["t-bluebay"]


def test_count_increments_per_render(client):
    url = f"/api/sop/tasks/{TASK}/guide"
    assert client.get(url, params={"render_date": "2026-12-02"}).status_code == 200
    assert client.get(url, params={"render_date": "2026-12-02"}).status_code == 200

    rows = client.get(f"/api/sop/tasks/{TASK}/usage").json()["items"]
    assert rows
    for row in rows:
        assert row["template_version"] == "v1"
        assert row["step_id"] == "greeting"
        assert row["use_count"] == 2


def test_count_is_scoped_by_version_and_step(client):
    url = f"/api/sop/tasks/{TASK}/guide"
    client.get(url, params={"render_date": "2026-12-02"})
    filtered = client.get(
        f"/api/sop/tasks/{TASK}/usage", params={"template_version": "v9"}
    ).json()["items"]
    assert filtered == []


def test_invisible_docs_are_not_counted(client):
    kb_task = TASK_IDS["t-kb"]
    client.get(f"/api/sop/tasks/{kb_task}/guide", params={"render_date": "2026-12-02"})
    rows = client.get(f"/api/sop/tasks/{kb_task}/usage").json()["items"]
    titles = {a["title"] for a in client.get(f"/api/sop/tasks/{kb_task}/guide").json()["assets"]}
    assert len(rows) == len(titles)

