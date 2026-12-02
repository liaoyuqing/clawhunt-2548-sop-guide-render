"""Unit tests for the token parser and the renderer."""
from app.sop.guide.renderer import merge_missing, render_template
from app.sop.guide.variable_parser import KNOWN_VARIABLES, parse_tokens


def test_known_variables_are_the_five_required():
    assert KNOWN_VARIABLES == ("企业名称", "联系人", "活动名", "会员经理", "日期")


def test_parse_tokens_reports_names_and_positions():
    assert parse_tokens("no tokens here") == []
    tokens = parse_tokens("A{企业名称}B")
    assert [t.name for t in tokens] == ["企业名称"]
    assert tokens[0].raw == "{企业名称}"


def test_missing_keeps_token_and_never_blanks():
    result = render_template("<p>{联系人}</p>", {"联系人": None})
    assert result.body == "<p>{联系人}</p>"
    assert result.missing_vars == ["联系人"]


def test_empty_string_counts_as_missing():
    result = render_template("<p>{联系人}</p>", {"联系人": ""})
    assert result.body == "<p>{联系人}</p>"
    assert result.missing_vars == ["联系人"]


def test_missing_order_is_first_occurrence_and_deduped():
    result = render_template("{a}{b}{a}", {})
    assert result.missing_vars == ["a", "b"]


def test_values_are_escaped():
    assert render_template("{x}", {"x": "<i>"}).body == "&lt;i&gt;"


def test_merge_missing_keeps_existing_order():
    target = ["a"]
    merge_missing(target, ["b", "a"])
    assert target == ["a", "b"]

