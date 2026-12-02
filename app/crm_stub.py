"""CRM stub (stand-in for S2-CRM core object service).

Integration point: replace ``CrmStub.get_business_context`` with a call to the
real S2-CRM API. Everything returned here is fictional test data.
"""
from __future__ import annotations

from dataclasses import dataclass

TASK_ALL_VARS = "11111111-1111-1111-1111-111111111111"
TASK_MISSING = "22222222-2222-2222-2222-222222222222"
TASK_XSS = "33333333-3333-3333-3333-333333333333"
TASK_KB = "44444444-4444-4444-4444-444444444444"


@dataclass(frozen=True)
class BusinessContext:
    enterprise_name: str | None = None
    contact_name: str | None = None
    activity_name: str | None = None
    member_manager_name: str | None = None


class CrmStub:
    """In-memory CRM. Swap the method body for a real HTTP call when S2-CRM lands."""

    def __init__(self, data: dict[str, BusinessContext] | None = None) -> None:
        self._data = data if data is not None else DEFAULT_CONTEXTS

    def get_business_context(self, task_id: str, user: object | None = None) -> BusinessContext | None:
        return self._data.get(task_id)


# Fictional business objects keyed by task id.
DEFAULT_CONTEXTS: dict[str, BusinessContext] = {
    TASK_ALL_VARS: BusinessContext(
        enterprise_name="蓝湾科技",
        contact_name="陈晨",
        activity_name="秋季会员沙龙",
        member_manager_name="李雷",
    ),
    # Missing contact and member manager -> drives missing_vars behaviour.
    TASK_MISSING: BusinessContext(
        enterprise_name="青藤商贸",
        contact_name=None,
        activity_name="产业对接会",
        member_manager_name=None,
    ),
    # Hostile values -> drives XSS escaping behaviour.
    TASK_XSS: BusinessContext(
        enterprise_name="海星<script>alert(1)</script>",
        contact_name='"张三" <img src=x onerror=alert(2)>',
        activity_name="年度大会",
        member_manager_name="王五",
    ),
    # Used for knowledge-base visibility filtering.
    TASK_KB: BusinessContext(
        enterprise_name="远山文化",
        contact_name="赵敏",
        activity_name="资源对接会",
        member_manager_name="孙悦",
    ),
}
