"""AC3: hostile variable values are escaped at the interpolation boundary."""
from app.seed import TASK_IDS
from app.sop.guide.html_escape import escape_value
from app.sop.guide.renderer import render_template

TASK = TASK_IDS["t-hostile"]


def _data(client):
    resp = client.get(f"/api/sop/tasks/{TASK}/guide", params={"render_date": "2026-12-02"})
    assert resp.status_code == 200
    return resp.json()


def test_script_tag_is_escaped(client):
    text = _data(client)["guide_text"]
    assert "<script" not in text
    assert "&lt;script&gt;" in text


def test_quotes_are_escaped(client):
    text = _data(client)["guide_text"]
    assert "&quot;" in text
    assert chr(34) + "张三" + chr(34) not in text


def test_angle_brackets_escaped(client):
    text = _data(client)["guide_text"]
    assert "<img" not in text
    assert "&lt;img" in text


def test_escaping_applies_to_all_assets(client):
    for asset in _data(client)["assets"]:
        assert "<script" not in asset["rendered_body"]
        assert "<img" not in asset["rendered_body"]


def test_escape_does_not_break_chinese_text():
    assert escape_value("蓝湾科技的陈晨") == "蓝湾科技的陈晨"


def test_template_markup_is_preserved(client):
    text = _data(client)["guide_text"]
    assert text.startswith("<p>") and text.endswith("</p>")


def test_raw_payload_not_present(client):
    text = _data(client)["guide_text"]
    assert "onerror=alert(2)>" not in text
    assert render_template("{联系人}", {"联系人": "<b>x</b>"}).body == "&lt;b&gt;x&lt;/b&gt;"

