"""Load the fictional fixture data into a fresh database."""
from __future__ import annotations

import json
import uuid
from pathlib import Path

from sqlalchemy.orm import Session

from app.sop.models.sop_task import SopAsset, SopTask

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"

# Fixed ids so tests and the demo script can address tasks directly.
TASK_IDS = {
    "t-bluebay": "11111111-1111-1111-1111-111111111111",
    "t-missing": "22222222-2222-2222-2222-222222222222",
    "t-hostile": "33333333-3333-3333-3333-333333333333",
    "t-kb": "44444444-4444-4444-4444-444444444444",
}

# Fixtures are keyed by the task id so the CRM stub can look a context up by id.
VERSION = {"t-bluebay": "v1", "t-missing": "v2", "t-hostile": "v1", "t-kb": "v1"}

TASK_ORG = "org-1"


def seed(session: Session) -> dict[str, str]:
    """Insert the four fictional tasks and their assets; return key -> task id."""
    assets_doc = json.loads((FIXTURES / "assets.json").read_text(encoding="utf-8"))

    for key, task_id in TASK_IDS.items():
        spec = assets_doc[task_id]
        session.add(
            SopTask(
                id=uuid.UUID(task_id),
                org_id=TASK_ORG,
                site_id="site-1",
                step_id=spec["step_id"],
                template_id="tpl-sop-01",
                template_version=VERSION[key],
                guide_body=spec["guide_text"],
                created_by="seed",
            )
        )
    session.flush()

    for key, task_id in TASK_IDS.items():
        spec = assets_doc[task_id]
        for item in spec["assets"]:
            session.add(
                SopAsset(
                    task_id=uuid.UUID(task_id),
                    org_id=TASK_ORG,
                    site_id="site-1",
                    step_id=spec["step_id"],
                    template_version=VERSION[key],
                    kind=item["kind"],
                    title=item["title"],
                    body=item.get("body"),
                    doc_id=item.get("doc_id"),
                    created_by="seed",
                )
            )
    session.commit()
    return dict(TASK_IDS)

