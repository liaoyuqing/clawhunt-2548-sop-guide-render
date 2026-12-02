"""Render a template body: substitute variables, keep missing ones intact.

Rules (mirrors README):

1. A token ``{name}`` is replaced only when the context holds a non-empty value.
2. Otherwise the token is emitted **verbatim** and ``name`` is reported. An
   empty string is never substituted, because a blank spot looks like the
   template simply had nothing there and the half-finished script gets sent.
3. Substituted values pass through ``escape_value`` only; the template markup
   around them is preserved.
4. Reported names are de-duplicated and keep first-occurrence order.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

from app.sop.guide.html_escape import escape_value
from app.sop.guide.variable_parser import VARIABLE_RE


@dataclass
class RenderResult:
    """Rendered body plus the variables that could not be filled."""

    body: str
    missing_vars: list[str] = field(default_factory=list)


def render_template(template: str, context: Mapping[str, str | None]) -> RenderResult:
    """Render ``template`` against ``context``."""
    missing: list[str] = []
    seen: set[str] = set()

    def _replace(match):
        name = match.group(1)
        value = context.get(name)
        if value is None or value == "":
            if name not in seen:
                seen.add(name)
                missing.append(name)
            return match.group(0)
        return escape_value(value)

    rendered = VARIABLE_RE.sub(_replace, template or "")
    return RenderResult(body=rendered, missing_vars=missing)


def merge_missing(target: list[str], extra: list[str]) -> None:
    """Append ``extra`` to ``target`` skipping names already present."""
    for name in extra:
        if name not in target:
            target.append(name)

