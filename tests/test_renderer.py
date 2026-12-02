from app.renderer import render_template


def test_known_variables_filled():
    ctx = {
        "企业名称": "蓝湾科技",
        "联系人": "陈晨",
        "活动名": "秋季会员沙龙",
        "会员经理": "李雷",
        "日期": "2026-12-02",
    }
    out, missing = render_template(
        "{企业名称}/{联系人}/{活动名}/{会员经理}/{日期}", ctx
    )
    assert out == "蓝湾科技/陈晨/秋季会员沙龙/李雷/2026-12-02"
    assert missing == []


def test_missing_keeps_placeholder_and_never_blank():
    out, missing = render_template("您好{联系人}，经理{会员经理}", {"联系人": None})
    assert "{联系人}" in out
    assert "{会员经理}" in out
    assert missing == ["联系人", "会员经理"]


def test_missing_dedup_and_stable_order():
    out, missing = render_template("{b}{a}{b}{a}", {})
    assert missing == ["b", "a"]
    assert out == "{b}{a}{b}{a}"


def test_unknown_variable_preserved():
    out, missing = render_template("已知{v未知}值", {"企业名称": "X"})
    assert "{v未知}" in out
    assert missing == ["v未知"]


def test_variable_value_escaped_but_template_html_kept():
    out, missing = render_template(
        "<p>{企业名称}</p>", {"企业名称": "<script>alert(1)</script>"}
    )
    assert "<script" not in out
    assert "&lt;script&gt;" in out
    assert out.startswith("<p>") and out.endswith("</p>")

