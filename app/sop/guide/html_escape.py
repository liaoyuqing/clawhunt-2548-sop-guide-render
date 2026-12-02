"""HTML escaping at the variable boundary.

Escaping is applied to the **substituted value**, never to the whole rendered
template: template bodies are authored HTML and must keep their structure.
"""
from __future__ import annotations

from html import escape
from typing import Mapping


def escape_value(value: str) -> str:
    """Escape one variable value for safe interpolation into HTML text/attrs."""
    return escape(str(value), quote=True)


def escape_context(context: Mapping[str, str | None]) -> dict[str, str | None]:
    """Escape every present value; ``None`` stays ``None`` so it is reported."""
    return {k: (None if v is None else escape_value(v)) for k, v in context.items()}

