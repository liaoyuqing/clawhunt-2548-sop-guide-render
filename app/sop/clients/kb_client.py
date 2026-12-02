"""Knowledge-base client (stand-in for S3-KB).

Integration point: replace ``KbClient.fetch_visible`` with the real S3-KB call.
Visibility is decided server-side before anything reaches the response: a
document is only returned when the current org is listed in ``visible_orgs``
and the current role is listed in ``visible_roles`` (an empty role list means
"every role"). All documents here are fictional test data.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class KbDocument:
    doc_id: str
    title: str
    body: str
    org_id: str
    visible_orgs: tuple[str, ...] = ()
    visible_roles: tuple[str, ...] = ()


DEFAULT_DOCUMENTS: tuple[KbDocument, ...] = (
    KbDocument(
        doc_id="doc-a",
        title="标准接待流程",
        body="<p>接待{企业名称}时，由{会员经理}负责引导。</p>",
        org_id="org-1",
        visible_orgs=("org-1",),
        visible_roles=(),
    ),
    KbDocument(
        doc_id="doc-b",
        title="他组织内部资料",
        body="<p>仅限其他组织查看。</p>",
        org_id="org-2",
        visible_orgs=("org-2",),
        visible_roles=(),
    ),
    KbDocument(
        doc_id="doc-c",
        title="管理员操作手册",
        body="<p>管理员专用。</p>",
        org_id="org-1",
        visible_orgs=("org-1",),
        visible_roles=("admin",),
    ),
    KbDocument(
        doc_id="doc-d",
        title="会员经理话术库",
        body="<p>{活动名}开场白。</p>",
        org_id="org-1",
        visible_orgs=("org-1",),
        visible_roles=("member", "admin"),
    ),
)


class KbClient:
    """In-memory knowledge base with per-org / per-role visibility."""

    def __init__(self, documents: tuple[KbDocument, ...] | None = None) -> None:
        self._documents = documents if documents is not None else DEFAULT_DOCUMENTS
        self.calls: list[tuple[str | None, str | None]] = []

    def fetch_visible(self, org_id: str | None, role: str | None) -> dict[str, KbDocument]:
        """Documents the caller may see, keyed by ``doc_id``."""
        self.calls.append((org_id, role))
        visible: dict[str, KbDocument] = {}
        for doc in self._documents:
            if org_id not in doc.visible_orgs:
                continue
            if doc.visible_roles and role not in doc.visible_roles:
                continue
            visible[doc.doc_id] = doc
        return visible

