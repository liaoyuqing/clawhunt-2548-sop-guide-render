"""Variable token parser for SOP guide templates.

A token is ``{name}`` where ``name`` is any run of characters without braces.
The five business variables required by the order live in ``KNOWN_VARIABLES`` so
the list has exactly one source of truth; ``README.md`` mirrors it.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

VARIABLE_RE = re.compile(r"\{([^{}]+)\}")

KNOWN_VARIABLES: tuple[str, ...] = (
    "企业名称",
    "联系人",
    "活动名",
    "会员经理",
    "日期",
)


@dataclass(frozen=True)
class Token:
    """One ``{name}`` occurrence inside a template body."""

    name: str
    raw: str
    start: int
    end: int

    @property
    def known(self) -> bool:
        return self.name in KNOWN_VARIABLES


def parse_tokens(template: str) -> list[Token]:
    """Return every variable token in ``template``, in source order."""
    return [
        Token(name=m.group(1), raw=m.group(0), start=m.start(), end=m.end())
        for m in VARIABLE_RE.finditer(template or "")
    ]


def missing_names(template: str, context: dict[str, str | None]) -> list[str]:
    """Names without a usable value, de-duplicated in first-occurrence order."""
    out: list[str] = []
    for token in parse_tokens(template):
        value = context.get(token.name)
        if value is None or value == "":
            if token.name not in out:
                out.append(token.name)
    return out

