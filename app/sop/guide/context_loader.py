"""Build the variable context for one render from the CRM business object."""
from __future__ import annotations

from datetime import date

from app.sop.clients.crm_client import BusinessObject


def build_context(business: BusinessObject | None, event_date: date | None = None) -> dict[str, str | None]:
    """Map the five variables onto the business object fields.

    ``{日期}`` comes from the render context date, which the endpoint lets a
    caller pin so tests are not clock-dependent.
    """
    when = (event_date or date.today()).isoformat()
    return {
        "企业名称": business.company_name if business else None,
        "联系人": business.contact_name if business else None,
        "活动名": business.event_name if business else None,
        "会员经理": business.member_manager if business else None,
        "日期": when,
    }

