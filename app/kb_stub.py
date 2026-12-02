"""Knowledge-base stub (stand-in for S3-KB).

Integration point: replace ``KbStub.list_visible_docs`` with a call to the real
S3-KB service. All documents below are fictional test data. The critical rule
is that documents outside the current user's visibility scope must be dropped
before they reach the response.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class KbDoc:
    doc_id: str
    title: str
    body: str
    org_id: str
    visible_orgs: tuple[str, ...] = ()
    visible_roles: tuple[str, ...] = ()  # empty == all roles


class KbStub:
    """In-memory knowledge base with per-org / per-role visibility."""

    def __init__(self, docs: list[KbDoc] | None = None) -> None:
        self._docs = docs if docs is not None else DEFAULT_DOCS

    def list_visible_docs(self, user) -> list[KbDoc]:
        org_id = getattr(user, "org_id", None)
        role = getattr(user, "role", None)
        visible: list[KbDoc] = []
        for doc in self._docs:
            if org_id not in doc.visible_orgs:
                continue
            if doc.visible_roles and role not in doc.visible_roles:
                continue
            visible.append(doc)
        return visible

    def get_doc(self, doc_id: str) -> KbDoc | None:
        for doc in self._docs:
            if doc.doc_id == doc_id:
                return doc
        return None


DEFAULT_DOCS: list[KbDoc] = [
    # Same org, all roles -> visible to org-1 member.
    KbDoc(
        doc_id="doc-a",
        title="标准接待流程",
        body="<p>接待{企业名称}时，由{会员经理}负责引导。</p>",
        org_id="org-1",
        visible_orgs=("org-1",),
        visible_roles=(),
    ),
    # Different org -> must NOT be returned to org-1 users.
    KbDoc(
        doc_id="doc-b",
        title="他组织内部资料",
        body="<p>仅限其他组织查看。</p>",
        org_id="org-2",
        visible_orgs=("org-2",),
        visible_roles=(),
    ),
    # Same org but role mismatch (admin-only) -> must NOT be returned to a member.
    KbDoc(
        doc_id="doc-c",
        title="管理员操作手册",
        body="<p>管理员专用。</p>",
        org_id="org-1",
        visible_orgs=("org-1",),
        visible_roles=("admin",),
    ),
    # Same org, member role -> visible.
    KbDoc(
        doc_id="doc-d",
        title="会员经理话术库",
        body="<p>{活动名}开场白。</p>",
        org_id="org-1",
        visible_orgs=("org-1",),
        visible_roles=("member", "admin"),
    ),
]

