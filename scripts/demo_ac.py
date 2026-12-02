"""Drive every acceptance criterion once and write the machine-readable table.

Writes ``docs/checks/ac-states.log`` plus one response snapshot per criterion
under ``docs/checks/responses/``. Exits non-zero if any row is False.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import create_app
from app.seed import TASK_IDS, seed
from app.sop.db import create_schema, make_engine
from app.sop.models.sop_asset_usage import SopAssetUsage

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "checks"
# `TEST_DATABASE_URL` switches the run to a real server; `AC_SUFFIX` names the artefacts
# so the PostgreSQL run does not overwrite the SQLite evidence.
SUFFIX = os.environ.get("AC_SUFFIX", "")
RESP = OUT / ("responses" + SUFFIX)

ROWS: list[tuple[str, str, str, str, bool, str]] = []


def record(ac: str, item: str, expected: str, actual, passed: bool, evidence: str) -> None:
    ROWS.append((ac, item, expected, str(actual), bool(passed), evidence))


def snapshot(name: str, payload: dict) -> str:
    RESP.mkdir(parents=True, exist_ok=True)
    path = RESP / name
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return "docs/checks/responses" + SUFFIX + "/" + name


def main() -> int:
    test_url = os.environ.get("TEST_DATABASE_URL")
    if test_url:
        engine = make_engine(test_url)
        from app.sop.models.base import Base

        Base.metadata.drop_all(engine)
        create_schema(engine)
    else:
        engine = create_engine(
            "sqlite+pysqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        create_schema(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    with factory() as session:
        seed(session)

    with TestClient(create_app(engine=engine)) as client:
        date_q = {"render_date": "2026-12-02"}

        full = client.get(f"/api/sop/tasks/{TASK_IDS['t-bluebay']}/guide", params=date_q).json()
        ev = snapshot("ac1-all-vars.json", full)
        text = full["guide_text"]
        for name, value in (
            ("企业名称", "蓝湾科技"),
            ("联系人", "陈晨"),
            ("活动名", "秋季会员沙龙"),
            ("会员经理", "李雷"),
            ("日期", "2026-12-02"),
        ):
            record("AC1", "变量" + name, "填充为 " + value, "正文包含=" + str(value in text), value in text, ev)
        record("AC1", "missing_vars 为空", "[]", full["missing_vars"], full["missing_vars"] == [], ev)

        miss = client.get(f"/api/sop/tasks/{TASK_IDS['t-missing']}/guide", params=date_q).json()
        ev = snapshot("ac2-missing.json", miss)
        body = miss["guide_text"]
        record("AC2", "缺失变量保留变量标记", "正文含 {联系人}", "含=" + str("{联系人}" in body), "{联系人}" in body, ev)
        record("AC2", "缺失变量未填空串", "正文含 {会员经理}", "含=" + str("{会员经理}" in body), "{会员经理}" in body, ev)
        record("AC2", "missing_vars 列出联系人", "含 联系人", "含=" + str("联系人" in miss["missing_vars"]), "联系人" in miss["missing_vars"], ev)
        record("AC2", "missing_vars 列出会员经理", "含 会员经理", "含=" + str("会员经理" in miss["missing_vars"]), "会员经理" in miss["missing_vars"], ev)

        xss = client.get(f"/api/sop/tasks/{TASK_IDS['t-hostile']}/guide", params=date_q).json()
        ev = snapshot("ac3-xss.json", xss)
        xt = xss["guide_text"]
        record("AC3", "输出不含 <script", "无 <script", "无" if "<script" not in xt else "有", "<script" not in xt, ev)
        record("AC3", "输出已转义", "含 &lt;script&gt;", "含" if "&lt;script&gt;" in xt else "无", "&lt;script&gt;" in xt, ev)
        record("AC3", "模板静态HTML保留", "以<p>开头</p>结尾", "保留" if xt.startswith("<p>") and xt.endswith("</p>") else "破坏", xt.startswith("<p>") and xt.endswith("</p>"), ev)

        kb = client.get(
            f"/api/sop/tasks/{TASK_IDS['t-kb']}/guide",
            headers={"X-User-Id": "u1", "X-Org-Id": "org-1", "X-Role": "member"},
            params=date_q,
        ).json()
        ev = snapshot("ac4-visibility.json", kb)
        titles = [a["title"] for a in kb["assets"]]
        record("AC4", "同 org 可见", "含 标准接待流程", "含" if "标准接待流程" in titles else "无", "标准接待流程" in titles, ev)
        record("AC4", "跨 org 不可见", "不含 他组织内部资料", "不含" if "他组织内部资料" not in titles else "含", "他组织内部资料" not in titles, ev)
        record("AC4", "角色不匹配不可见", "不含 管理员操作手册", "不含" if "管理员操作手册" not in titles else "含", "管理员操作手册" not in titles, ev)

        with factory() as session:
            session.execute(delete(SopAssetUsage))
            session.commit()
        client.get(f"/api/sop/tasks/{TASK_IDS['t-bluebay']}/guide", params=date_q)
        client.get(f"/api/sop/tasks/{TASK_IDS['t-bluebay']}/guide", params=date_q)
        usage = client.get(f"/api/sop/tasks/{TASK_IDS['t-bluebay']}/usage").json()
        ev = snapshot("usage.json", usage)
        counts = {(r["template_version"], r["step_id"]): r["use_count"] for r in usage["items"]}
        record("STATS", "按模板版本+步骤统计", "渲染两次计数=2", counts, all(v == 2 for v in counts.values()) and bool(counts), ev)

    OUT.mkdir(parents=True, exist_ok=True)
    lines = ["AC | item | expected | actual | PASS | evidence"]
    lines += [" | ".join(str(c) for c in row) for row in ROWS]
    (OUT / ("ac-states" + SUFFIX + ".log")).write_text("\n".join(lines) + "\n", encoding="utf-8")

    failed = [r for r in ROWS if not r[4]]
    print("\n".join(lines))
    print()
    print("ROWS=", len(ROWS), "FAILED=", len(failed))
    print("DATABASE=", "postgresql" if test_url else "sqlite")
    print("ALL_AC_PASS=", not failed)
    engine.dispose()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

