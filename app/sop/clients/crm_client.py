"""CRM client (stand-in for S2-CRM core object service).

Integration point: replace ``CrmStub.fetch_context`` with a real HTTP call. The
five variables map onto the five attributes of ``BusinessObject`` one to one.
Everything here is fictional test data loaded from ``fixtures/business_objects.json``.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "business_objects.json"


@dataclass(frozen=True)
class BusinessObject:
    """The fictional business object a guide is rendered against."""

    company_name: str | None = None
    contact_name: str | None = None
    event_name: str | None = None
    member_manager: str | None = None


class CrmStub:
    """In-memory CRM. Swap ``fetch_context`` for the real S2-CRM call later."""

    def __init__(self, data: dict[str, dict] | None = None) -> None:
        if data is None:
            data = json.loads(FIXTURE.read_text(encoding="utf-8"))
        self._data = {k: BusinessObject(**v) for k, v in data.items()}
        self.calls: list[tuple[str, str | None]] = []

    def fetch_context(self, task_id: str, user_id: str | None = None) -> BusinessObject | None:
        """Return the business object for ``task_id``, or ``None`` when unknown."""
        self.calls.append((task_id, user_id))
        return self._data.get(task_id)

