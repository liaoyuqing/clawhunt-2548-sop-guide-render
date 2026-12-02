"""End-to-end AC demonstration.

Writes docs/checks/ac-states.log (machine-readable expected/actual rows) and
dumps raw JSON responses under docs/checks/responses/. Runs on in-memory
SQLite by default; set TEST_DATABASE_URL to run the same flow on PostgreSQL 16.
"""
from __future__ import annotations

import json
import os
import sys

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.crm_stub import TASK_ALL_VARS, TASK_KB, TASK_MISSING, TASK_XSS
from app.main import create_app
from app.models import Base
from app.seed import seed

PLACEHOLDER_CONTACT = "{" + "联系人" + "}"
PLACEHOLDER_MANAGER = "{" + "会员经理" + "}"


def _engine():
    url = os.environ.get("TEST_DATABASE_URL")
    if url:
        eng = create_engine(url, pool_pre_ping=True)
    else:
        eng = create_engine(
            "sqlite+pysqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    Base.metadata.drop_all(eng)
    Base.metadata.create_all(eng)
    return eng


def main() -> int:
    eng = _engine()
    Session = sessionmaker(bind=eng, expire_on_commit=False)
    with Session() as s:
        seed(s)
    client = TestClient(create_app(db_engine=eng))

    rows = []
    evdir = os.path.join("docs", "checks", "responses")
    os.makedirs(evdir, exist_ok=True)

    def call(task, headers=None):
        return client.get(
            "/api/sop/tasks/" + task + "/guide",
            headers=headers,
            params={"render_date": "2026-12-02"},
        )

    def dump(name, data):
        with open(os.path.join(evdir, name), "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)

    def record(ac, item, expected, actual, ok, evidence):
        rows.append((ac, item, expected, actual, ok, evidence))

    # AC1
    d = call(TASK_ALL_VARS).json()
    dump("ac1-all-vars.json", d)
    body = d["guide"]["body_html"]
    for name, val in [
        ("企业名称", "蓝湾科技"),
        ("联系人", "陈晨"),
        ("活动名", "秋季会员沙龙"),
        ("会员经理", "李雷"),
        ("日期", "2026-12-02"),
    ]:
        record("AC1", "变量" + name, "填充为 " + val, "正文包含=" + str(val in body), val in body, "ac1-all-vars.json")
    record("AC1", "missing_vars 为空", "[]", str(d["missing_vars"]), d["missing_vars"] == [], "ac1-all-vars.json")

    # AC2
    d = call(TASK_MISSING).json()
    dump("ac2-missing.json", d)
    body = d["guide"]["body_html"]
    mv = d["missing_vars"]
    record("AC2", "缺失变量保留变量标记", "正文含 " + PLACEHOLDER_CONTACT, "含=" + str(PLACEHOLDER_CONTACT in body), PLACEHOLDER_CONTACT in body, "ac2-missing.json")
    record("AC2", "缺失变量未填空串", "正文含 " + PLACEHOLDER_MANAGER, "含=" + str(PLACEHOLDER_MANAGER in body), PLACEHOLDER_MANAGER in body, "ac2-missing.json")
    record("AC2", "missing_vars 列出联系人", "含 联系人", "含=" + str("联系人" in mv), "联系人" in mv, "ac2-missing.json")
    record("AC2", "missing_vars 列出会员经理", "含 会员经理", "含=" + str("会员经理" in mv), "会员经理" in mv, "ac2-missing.json")

    # AC3
    d = call(TASK_XSS).json()
    dump("ac3-xss.json", d)
    body = d["guide"]["body_html"]
    record("AC3", "输出不含 <script", "无 <script", "无" if "<script" not in body else "有", "<script" not in body, "ac3-xss.json")
    record("AC3", "输出已转义", "含 &lt;script&gt;", "含" if "&lt;script&gt;" in body else "缺", "&lt;script&gt;" in body, "ac3-xss.json")
    tmpl_ok = body.startswith("<p>") and body.endswith("</p>")
    record("AC3", "模板静态HTML保留", "以<p>开头</p>结尾", "保留" if tmpl_ok else "丢失", tmpl_ok, "ac3-xss.json")

    # AC4
    d = call(TASK_KB, headers={"X-User-Id": "u1", "X-Org-Id": "org-1", "X-Role": "member"}).json()
    dump("ac4-visibility.json", d)
    titles = [a["title"] for a in d["assets"]]
    record("AC4", "同 org 可见", "含 标准接待流程", "含" if "标准接待流程" in titles else "缺", "标准接待流程" in titles, "ac4-visibility.json")
    record("AC4", "跨 org 不可见", "不含 他组织内部资料", "不含" if "他组织内部资料" not in titles else "含", "他组织内部资料" not in titles, "ac4-visibility.json")
    record("AC4", "角色不匹配不可见", "不含 管理员操作手册", "不含" if "管理员操作手册" not in titles else "含", "管理员操作手册" not in titles, "ac4-visibility.json")

    # Usage stats: reset counters, then exactly two renders -> count == 2 per asset.
    from app.models import AssetUsageStat
    with Session() as s:
        s.query(AssetUsageStat).delete()
        s.commit()
    call(TASK_ALL_VARS)
    call(TASK_ALL_VARS)
    u = client.get("/api/sop/tasks/" + TASK_ALL_VARS + "/usage").json()
    dump("usage.json", u)
    counts = {}
    for item in u["items"]:
        counts[(item["template_version"], item["step"])] = item["use_count"]
    ok = bool(counts) and all(v == 2 for v in counts.values())
    record("STATS", "按模板版本+步骤统计", "渲染两次计数=2", str(counts), ok, "usage.json")

    lines = ["AC | item | expected | actual | PASS | evidence"]
    allok = True
    for ac, item, expected, actual, ok, ev in rows:
        allok = allok and ok
        lines.append(ac + " | " + item + " | " + expected + " | " + actual + " | " + str(ok) + " | docs/checks/responses/" + ev)
    out = "\n".join(lines) + "\n"
    os.makedirs(os.path.join("docs", "checks"), exist_ok=True)
    with open(os.path.join("docs", "checks", "ac-states.log"), "w", encoding="utf-8") as fh:
        fh.write(out)
    print(out)
    print("ALL_AC_PASS=", allok)
    return 0 if allok else 1


if __name__ == "__main__":
    sys.exit(main())
