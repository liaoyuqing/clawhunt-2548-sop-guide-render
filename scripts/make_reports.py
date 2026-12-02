"""Build the five evidence reports promised in the proposal.

Everything in reports/ is produced here from two real inputs: the pytest run for
the matching test module and the response snapshots written by scripts/demo_ac.py.
Re-run after a behaviour change instead of editing the reports by hand.

    python scripts/demo_ac.py        # SQLite response snapshots first
    python scripts/make_reports.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKS = ROOT / "docs" / "checks"
RESPONSES = CHECKS / "responses"
REPORTS = ROOT / "reports"

AC = [
    (
        "ac1-variable-fill.txt",
        "tests/test_variable_fill.py",
        [
            "AC1 5 个变量都能从虚构业务对象正确填充（测试）",
            "",
            "判定：渲染后的 guide_text 与各资产 rendered_body 中，五个变量位置都是",
            "虚构业务对象里的真实取值，且不留任何未替换的变量标记。",
        ],
    ),
    (
        "ac2-missing-vars.txt",
        "tests/test_missing_vars.py",
        [
            "AC2 缺失变量保留变量标记并出现在 missing_vars 中（测试）",
            "",
            "判定：变量取不到值时变量标记原样留在输出里，变量名进入 missing_vars；",
            "不填空字符串、不填默认值、不静默跳过。",
        ],
    ),
    (
        "ac3-html-escape.txt",
        "tests/test_html_escape.py",
        [
            "AC3 变量值中含 script 标签时输出被转义（测试）",
            "",
            "判定：输出中不含裸 script 标签片段，危险字符变成 HTML 实体；模板自身的",
            "静态标记（段落标签）不受影响，中文与正常标点不变。",
        ],
    ),
    (
        "ac4-kb-visibility.txt",
        "tests/test_kb_visibility.py",
        [
            "AC4 当前用户不可见的知识文档不出现在返回中（测试）",
            "",
            "判定：kb_doc 类资产按当前用户 org 与角色过滤，不可见条目不返回也不报错；",
            "全部不可见时该批资产为空数组而非 403。",
        ],
    ),
]

PROOF = {
    "ac1-variable-fill.txt": "ac1-all-vars.json",
    "ac2-missing-vars.txt": "ac2-missing.json",
    "ac3-html-escape.txt": "ac3-xss.json",
    "ac4-kb-visibility.txt": "ac4-visibility.json",
}


def run_pytest(target: str) -> tuple[str, int]:
    env = dict(os.environ)
    env["PYTHONPATH"] = "."
    env["PYTHONIOENCODING"] = "utf-8"
    cmd = [sys.executable, "-m", "pytest", "-v", "-p", "no:cacheprovider", target]
    proc = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    return proc.stdout + proc.stderr, proc.returncode


def summary_line(out: str) -> str:
    tail = [ln for ln in out.splitlines() if " passed" in ln or " failed" in ln]
    return tail[-1].strip("= ") if tail else "未取到汇总行"


def excerpt(name: str, limit: int = 40) -> str:
    path = RESPONSES / name
    if not path.exists():
        return "（缺少响应快照 " + name + "，先运行 python scripts/demo_ac.py）"
    data = json.loads(path.read_text(encoding="utf-8"))
    text = json.dumps(data, ensure_ascii=False, indent=2).splitlines()
    if len(text) > limit:
        text = text[:limit] + ["  ... (truncated)"]
    return "\n".join(text)


def main() -> int:
    REPORTS.mkdir(exist_ok=True)
    failures = 0
    for filename, target, header in AC:
        out, code = run_pytest(target)
        failures += 0 if code == 0 else 1
        body = [
            *header,
            "",
            "命令：python -m pytest -v " + target,
            "结果：" + summary_line(out),
            "",
            "=" * 72,
            "pytest 输出",
            "=" * 72,
            out.rstrip(),
            "",
            "=" * 72,
            "真实响应快照（scripts/demo_ac.py 产出）",
            "=" * 72,
            excerpt(PROOF[filename]),
            "",
        ]
        (REPORTS / filename).write_text("\n".join(body), encoding="utf-8")
        print(filename + ": " + ("PASS" if code == 0 else "FAIL"))

    out, code = run_pytest("tests")
    failures += 0 if code == 0 else 1
    body = [
        "全量回归：python -m pytest -v tests",
        "",
        "结果：" + summary_line(out),
        "覆盖：AC1-AC4 四个验收模块 + 解析器/渲染器单元用例 + 使用次数统计。",
        "",
        "=" * 72,
        out.rstrip(),
        "",
    ]
    (REPORTS / "pytest-sop-guide.txt").write_text("\n".join(body), encoding="utf-8")
    print("pytest-sop-guide.txt: " + ("PASS" if code == 0 else "FAIL"))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
