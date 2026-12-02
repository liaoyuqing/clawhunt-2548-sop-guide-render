# SOP 步骤指引与关联资产变量渲染接口

`GET /api/sop/tasks/{id}/guide` —— 返回 SOP 任务当前步骤的指引与关联资产，
把话术 / 模板资产正文里的变量用业务对象上下文填充，按可见范围过滤知识文档，
并按模板版本与步骤统计资产使用次数。

技术栈：Python 3.11+ / FastAPI / SQLAlchemy 2 / Alembic / PostgreSQL 16（默认回归用 SQLite）。

> 全部数据为虚构测试数据，不含任何真实企业或个人信息。

## 目录结构

```
app/
  main.py        FastAPI 应用与两个 GET 接口
  renderer.py    变量解析器（{变量名} 语法、缺失收集、变量级 HTML 转义）
  crm_stub.py    CRM 接口桩（S2-CRM 对接点）
  kb_stub.py     知识库接口桩（S3-KB 对接点，含可见范围过滤）
  stats.py       按模板版本+步骤的资产使用次数统计
  models.py      SQLAlchemy 2 模型（sop_tasks / sop_assets / asset_usage_stats）
  db.py          数据库连接（URL 只从环境变量读）
  seed.py        虚构种子数据
  schemas.py     Pydantic 响应模型
alembic/         迁移脚本（0001_initial）
tests/           13 条用例，覆盖 AC1-AC4 + 渲染器单元 + 统计
scripts/demo_ac.py 端到端 AC 取证脚本，输出 docs/checks/ac-states.log
```

## 运行

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt

# 默认 SQLite 回归（无需外部服务）
export PYTHONPATH=.
python -m alembic upgrade head
python -m uvicorn app.main:app --port 8000
```

生产 / 集成环境指向 PostgreSQL 16：把连接串放进环境变量 `PG16_URL`（或 `DATABASE_URL`），
应用和 Alembic 都只从环境变量读取，不在仓库里硬编码任何地址或口令。示例：

```bash
# 口令等敏感值由部署方注入，示例中写作 <password>
export PG16_URL="postgresql+psycopg://postgres:<password>@<db-host>:5432/<db>"
python -m alembic upgrade head
```

## 接口

### GET /api/sop/tasks/{id}/guide

可选 query `render_date`（ISO 日期，注入「日期」变量以便测试）；请求头 `X-User-Id` / `X-Org-Id` / `X-Role`
代表当前用户（默认 org-1 / member）。返回：

```json
{
  "task_id": "...", "org_id": "org-1", "current_step": "greeting",
  "template_id": "tpl-sop-01", "template_version": "v1",
  "guide": { "title": "...", "body_html": "..." },
  "assets": [
    { "asset_id": "...", "asset_type": "script", "title": "...",
      "body_html": "...", "missing_vars": [] }
  ],
  "missing_vars": []
}
```

### GET /api/sop/tasks/{id}/usage

返回按 `template_version` + `step` 聚合的资产使用次数；可加 `template_version` / `step` 过滤。

## 变量清单

渲染器显式支持以下 5 个变量，`KNOWN_VARIABLES`（`app/renderer.py`）为唯一清单，
新增变量只需在 `build_context`（`app/main.py`）补一个映射即可扩展：

| 变量 | 取值来源 |
| --- | --- |
| `{企业名称}` | CRM.enterprise.name |
| `{联系人}` | CRM.contact.name |
| `{活动名}` | CRM.activity.name |
| `{会员经理}` | CRM.member_manager.name |
| `{日期}` | 上下文日期（可经 `render_date` 注入固定值以便测试） |

## 缺失变量的处理规则

- 变量**取不到值**（`None` 或空串）时，变量标记 `{变量名}` **原样保留**在输出里，
  **绝不替换成空字符串**；同时把变量名加入响应 `missing_vars`。
- `missing_vars` **按首次出现顺序去重**，跨指引正文与各资产合并，顺序稳定可复现。
- 未知变量（不在清单内）同样原样保留并计入 `missing_vars`，不会被静默丢弃。
- 反例断言：`tests/test_ac2_missing.py` 断言输出含 `{联系人}` 且 `missing_vars` 含 `联系人`。

## XSS 策略：变量级转义（而非整篇转义）

**采用变量级转义**：只对**替换进来的变量值**调用 HTML 转义（`html.escape(..., quote=True)`，
`<`→`&lt;`、`>`→`&gt;`、`&`→`&amp;`、引号→`&quot;`/`&#x27;`），**模板自身的静态 HTML 结构保持原样**。

为什么不整篇转义：模板资产本身就是 HTML（标题、段落、列表等），整篇转义会把合法结构变成
可见的标签文本，破坏渲染语义。变量级转义精确命中「数据进入 HTML」的边界：把变量当作纯文本
插值并转义，模板结构不受影响，这是 HTML 模板渲染防 XSS 的通行做法。

- 反例断言：`tests/test_ac3_xss.py` 注入 `<script>` 与 `<img onerror>` 值，断言输出不含 `<script`/`<img`，
  含 `&lt;script&gt;`，且静态模板仍以 `<p>` 开头、`</p>` 结尾。

## 可见范围规则（kb_doc）

`kb_doc` 类资产调 `KbStub.list_visible_docs(user)` 取当前用户可见文档集合，只返回命中的资产：

| 场景 | 规则 | 结果 |
| --- | --- | --- |
| 同 org、角色匹配或全角色可见 | `org_id ∈ visible_orgs` 且（`visible_roles` 为空或含当前角色） | 返回 |
| 跨 org | 当前 `org_id ∉ visible_orgs` | 丢弃 |
| 角色不匹配 | `visible_roles` 非空且不含当前角色 | 丢弃 |

任务本身也做 org 隔离：跨 org 访问任务返回 404。

## 使用次数统计

每次渲染资产时，`stats.record_usage` 在 `asset_usage_stats` 表上按
`(org_id, template_id, template_version, step, asset_id)` 唯一键 `+1`（首个为 1）。
查询用 `GET /api/sop/tasks/{id}/usage` 或直接查表，按模板版本与步骤分组。
反例/正例：渲染两次后该资产计数为 2（`tests/test_stats.py`、`docs/checks/ac-states.log`）。

## CRM / KB 对接点

- **CRM**：`app/crm_stub.py::CrmStub.get_business_context(task_id, user)` 返回 `BusinessContext`。
  对接真实 S2-CRM 时，改此方法为 HTTP 调用并按字段映射到 `enterprise_name/contact_name/activity_name/member_manager_name` 即可，其余代码不变。
- **KB**：`app/kb_stub.py::KbStub.list_visible_docs(user)` 返回当前用户可见 `KbDoc` 列表，`get_doc(doc_id)` 取正文。
  对接真实 S3-KB 时替换这两处；**可见范围过滤必须保留在服务端返回前**。

## 测试

```bash
export PYTHONPATH=.
python -m pytest -v                     # SQLite 回归
TEST_DATABASE_URL="postgresql+psycopg://..." python -m pytest -v   # 真实 PostgreSQL 16
python scripts/demo_ac.py               # 端到端 AC 取证
```

当前结果：SQLite 13 passed；PostgreSQL 16.16 上 13 passed（见 `docs/checks/`）。

## 证据

- `docs/checks/pytest-sqlite.log` / `docs/checks/pytest-pg16.log`：两套数据库的 pytest 详细输出
- `docs/checks/alembic-sqlite.log` / `docs/checks/alembic-pg16.log`：迁移在 SQLite 与 PG16 上的执行日志
- `docs/checks/ac-states.log` / `docs/checks/ac-states-pg16.log`：AC1-AC4 逐项 expected/actual 机器可读表
- `docs/checks/responses/*.json`：对应接口的真实响应快照
