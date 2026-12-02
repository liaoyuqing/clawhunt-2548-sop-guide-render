"""Variable renderer for SOP guide assets.

Design: **variable-level escaping**. Only the substituted variable values are
HTML-escaped. The static template markup (the legitimate HTML produced by the
template author) is kept verbatim. This lets a template carry real HTML
structure while still neutralising any hostile value coming from CRM/KB.
"""
from __future__ import annotations

import re
from html import escape
from typing import Mapping

PLACEHOLDER_RE = re.compile(r"\{([^{}]+)\}")

# The five variables required by the order. Kept explicit and ordered so the
# list is stable and auditable; extend by adding another entry here and
# supplying the value in the context mapping.
KNOWN_VARIABLES: tuple[str, ...] = (
    "企业名称",
    "联系人",
    "活动名",
    "会员经理",
    "日期",
)


def render_template(template: str, context: Mapping[str, str | None]) -> tuple[str, list[str]]:
    """Render ``template`` with ``context``.

    A placeholder ``{name}`` is replaced only when the context has a non-empty
    value for ``name``. When the value is missing (``None`` or empty string) the
    original placeholder token is kept **verbatim** (never replaced by an empty
    string) and the name is collected in ``missing_vars``.

    ``missing_vars`` is de-duplicated and keeps first-occurrence order so the
    output is stable across runs.
    """
    missing: list[str] = []
    seen: set[str] = set()

    def _replace(match: re.Match[str]) -> str:
        name = match.group(1)
        value = context.get(name)
        if value is None or (isinstance(value, str) and value == ""):
            if name not in seen:
                seen.add(name)
                missing.append(name)
            return match.group(0)
        return escape(str(value), quote=True)

    rendered = PLACEHOLDER_RE.sub(_replace, template)
    return rendered, missing

