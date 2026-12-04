# 功能点映射表 · 索引

> **这份文件是索引，不是规格。** 所有内容都指向别处；冲突时以 `docs/spec/` 为准（见 `../AGENTS.md` §0）。
> 生成于 2026-12-04，对应代码基线：`app/` 16 模块 1184 行、`frontend/src/` 8 文件 727 行、151 passed。

## 怎么用这张表

| 你想干什么 | 从哪张表进 |
| --- | --- |
| 从一句需求追到代码、测试、证据 | [表 A 功能点总表](#表-a-功能点总表fr-1--fr-10) |
| 看非功能要求落在哪 | [表 B 非功能需求](#表-b-非功能需求nfr-1--nfr-7) |
| 看接口契约 C1–C5 | [表 C 契约索引](#表-c-接口契约索引c1c5) |
| 看某个设计决定被哪段代码兑现 | [表 D 决策索引](#表-d-设计决策索引d1d7) |
| 看抄了哪个开源项目、抄的哪一块 | [表 E 开源对标](#表-e-开源仓库对标) |
| 看已知做不到的 | [表 F 已知限制](#表-f-已知限制与漏网) |

**链接约定**：链接点开是文件，标签里的 `:143` 是该文件的行号——VS Code 里 `Ctrl+G` 输行号直达；GitHub 网页把 URL 末尾加 `#L143`。技术文档 §14 声明：**技术文档正文里的 `:行号` 指母文档，不指它自己**；本表的行号全部是各自文件里的真实行号（2026-12-04 核对）。

---

## 表 A 功能点总表（FR-1 ~ FR-10）

列含义：**需求** → PRD 原文位置；**验收** → AC；**设计** → 技术文档契约/决策编号；**代码** → 实现入口；**测试** → 断言位置；**证据** → POC 或验收记录。

| 功能点 | 优先级 | 需求（PRD） | 验收 | 设计（技术文档） | 代码入口 | 前端 | 测试 | 证据 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **FR-1** 自然语言提问 | MUST | [§5 :149](spec/PRD-智能问数系统MVP.md#5-功能需求) | AC-1 | [C1 :189](spec/技术设计文档-智能问数系统.md#41-c1-主接口) | [`app/api/ask.py:59`](../app/api/ask.py) `@router.post("/api/ask")`、[`:60`](../app/api/ask.py) `ask()` | [`AskForm.vue:30`](../frontend/src/components/AskForm.vue) 发送、[`:32`](../frontend/src/components/AskForm.vue) 取消、[`App.vue:176`](../frontend/src/App.vue) `cancelAsk()` | [`test_api_contract.py:42`](../tests/test_api_contract.py) | [POC-01](poc/POC-01-loop.md#结论) |
| **FR-2** 生成只读 SQL 返回表格 | MUST | [§5 :150](spec/PRD-智能问数系统MVP.md#5-功能需求) | AC-1、AC-2 | [C1 :189](spec/技术设计文档-智能问数系统.md#41-c1-主接口)、[C4 :275](spec/技术设计文档-智能问数系统.md#44-c4-执行与截断) | [`app/core/llm_client.py:77`](../app/core/llm_client.py) `ask()`、[`app/core/executor.py:171`](../app/core/executor.py) `run()`、中文标签 [`executor.py:114`](../app/core/executor.py) `_column_labels()` | [`ResultTable.vue`](../frontend/src/components/ResultTable.vue) | [`test_executor_limits.py`](../tests/test_executor_limits.py) 类型映射 | [POC-01](poc/POC-01-loop.md#结论)、[POC-03](poc/POC-03-limits.md#结论) |
| **FR-3** 图表自动呈现 | MUST | [§5 :151](spec/PRD-智能问数系统MVP.md#5-功能需求) | AC-3 | [C5 :284](spec/技术设计文档-智能问数系统.md#45-c5-图表选择)、[D3 :181](spec/技术设计文档-智能问数系统.md#3-关键技术决策) 后端规则引擎 | [`app/core/chart_selector.py:13`](../app/core/chart_selector.py) `choose()` | [`ChartCard.vue`](../frontend/src/components/ChartCard.vue)、[`App.vue:121`](../frontend/src/App.vue) `normalizeChart` | [`test_chart_selector.py:15`](../tests/test_chart_selector.py) 起 7 例 | [POC-05](poc/POC-05-frontend.md#结论) |
| **FR-3a** 双度量呈现 | SHOULD | [§5 :152](spec/PRD-智能问数系统MVP.md#5-功能需求) | AC-3 | [C5 :284](spec/技术设计文档-智能问数系统.md#45-c5-图表选择) 主度量 + `brief` | [`chart_selector.py:13`](../app/core/chart_selector.py) 取主度量 | [`ResultTable.vue`](../frontend/src/components/ResultTable.vue) 两列 | [`test_chart_selector.py:44`](../tests/test_chart_selector.py) | [POC-05](poc/POC-05-frontend.md#结论) |
| **FR-4** 只读安全闸门 | MUST | [§5 :153](spec/PRD-智能问数系统MVP.md#5-功能需求) | AC-4 | [C3 :252](spec/技术设计文档-智能问数系统.md#43-c3-安全闸门) 六道闸门、[D1 :177](spec/技术设计文档-智能问数系统.md#3-关键技术决策) AST 白名单 | [`app/core/sql_guard.py:82`](../app/core/sql_guard.py) `check()`、[`:53`](../app/core/sql_guard.py) `with_limit()`、[`:26`](../app/core/sql_guard.py) `Reason`、[`:36`](../app/core/sql_guard.py) `GuardResult` | — （拒绝在 API 层返回） | [`test_sql_guard.py:44`](../tests/test_sql_guard.py)、[`test_sql_guard_samples.py:116`](../tests/test_sql_guard_samples.py)、**R-1** [`test_ask_flow.py:25`](../tests/test_ask_flow.py) 闸门拒绝不碰库 | [POC-02](poc/POC-02-guard.md#结论) 44 条 0 误杀 0 漏杀 |
| **FR-5** 失败可解释、可重试 | MUST | [§5 :154](spec/PRD-智能问数系统MVP.md#5-功能需求) | AC-5 | [D2 :179](spec/技术设计文档-智能问数系统.md#3-关键技术决策) 错误回灌、[§4.4 :275](spec/技术设计文档-智能问数系统.md#44-c4-执行与截断) 5 类错误码 | [`app/core/errors.py:28`](../app/core/errors.py) `message_for()`、[`:32`](../app/core/errors.py) `hint_for()`、[`ask.py:60`](../app/api/ask.py) 重试循环 | [`App.vue:113`](../frontend/src/App.vue) `error` | [`test_ask_flow.py`](../tests/test_ask_flow.py) 自修复 | [POC-04](poc/POC-04-model.md#结论) |
| **FR-6** 结果规模可控 | MUST | [§5 :155](spec/PRD-智能问数系统MVP.md#5-功能需求) | AC-6 | [C4 :275](spec/技术设计文档-智能问数系统.md#44-c4-执行与截断) `LIMIT` 上限 | [`sql_guard.py:53`](../app/core/sql_guard.py) `with_limit()`、[`executor.py:171`](../app/core/executor.py) `truncated` | [`App.vue`](../frontend/src/App.vue) 截断提示 | [`test_executor_limits.py:170`](../tests/test_executor_limits.py) 1500→1000 | [POC-03](poc/POC-03-limits.md#结论) |
| **FR-7** 非数据问题拒答 | MUST | [§5 :156](spec/PRD-智能问数系统MVP.md#5-功能需求) | AC-7 | [C2 :237](spec/技术设计文档-智能问数系统.md#42-c2-模型输出协议)、[D4 :182](spec/技术设计文档-智能问数系统.md#3-关键技术决策) | [`llm_client.py:77`](../app/core/llm_client.py) `NOT_DATA_QUESTION`、[`ask.py:60`](../app/api/ask.py) 分支 | [`App.vue:113`](../frontend/src/App.vue) 错误条 | [`test_ask_flow.py`](../tests/test_ask_flow.py) | [POC-04](poc/POC-04-model.md#结论) |
| **FR-8** 口径声明 | MUST | [§5 :157](spec/PRD-智能问数系统MVP.md#5-功能需求) | AC-8 | [C2 :237](spec/技术设计文档-智能问数系统.md#42-c2-模型输出协议) `assumed` | [`app/core/prompt_builder.py:63`](../app/core/prompt_builder.py) `build()`、[`ask.py:60`](../app/api/ask.py) 收集 `assumed` | [`App.vue:127`](../frontend/src/App.vue) `assumedText` | [`test_api_contract.py:42`](../tests/test_api_contract.py) 12 键含 `assumed` | [POC-04](poc/POC-04-model.md#结论) |
| **FR-9** 调试信息（内部） | MUST | [§5 :158](spec/PRD-智能问数系统MVP.md#5-功能需求) | AC-9 | [C1 :189](spec/技术设计文档-智能问数系统.md#41-c1-主接口) 12 键 | [`app/api/ask.py:60`](../app/api/ask.py) 组装 `tokens`/`retried`/`elapsed_ms` | [`DebugBar.vue`](../frontend/src/components/DebugBar.vue) 默认折叠、[`App.vue:115`](../frontend/src/App.vue) `raw` | [`test_api_contract.py:42`](../tests/test_api_contract.py) | [POC-01](poc/POC-01-loop.md#结论) |
| **FR-10** 多轮追问记忆 | COULD | [§5 :159](spec/PRD-智能问数系统MVP.md#5-功能需求) | — | 有意不做 **O5**；`session_id` 仅调试键 | [`ask.py:23`](../app/api/ask.py) `AskRequest.session_id`、[`client.js:9`](../frontend/src/api/client.js) 透传 | [`App.vue:141`](../frontend/src/App.vue) `ask()` | — | 技术文档 [§12 :449](spec/技术设计文档-智能问数系统.md#12-已知限制与未解项) |

**三句演示问句的落点**（PRD §8 的 S1–S3）：

| 场景 | 问句 | 期望 | 代码链 | 测试 |
| --- | --- | --- | --- | --- |
| S1 | 2024 年下载量前 10 的文献 | `row_count=7`、首行 3300、`chart=bar` | `ask.py:60` → `llm_client.py:77` → `sql_guard.py:82` → `executor.py:171` → `chart_selector.py:13` | [`test_e2e_real.py:38`](../tests/test_e2e_real.py) |
| S2 | 最近 7 天各库检索次数趋势 | 8 行、`chart=line` | 同上；时区靠 `compose.yaml` `--default-time-zone=+08:00` | [`test_e2e_real.py:56`](../tests/test_e2e_real.py) |
| S3 | 各学院下载量 Top5（双度量） | 双列、`chart=bar` | 同上 + FR-3a | [`test_e2e_real.py:64`](../tests/test_e2e_real.py) |

---

## 表 B 非功能需求（NFR-1 ~ NFR-7）

| 编号 | 类别 | 要求（PRD §6） | 落在哪 | 怎么验 |
| --- | --- | --- | --- | --- |
| **NFR-1** 性能 | p50≤6s、p95≤15s、单 SQL 10–50ms、总预算 75s | [:252](spec/PRD-智能问数系统MVP.md#6-非功能需求) | [`app/config.py`](../app/config.py) 超时常量、[`executor.py:171`](../app/core/executor.py) 执行超时 | 20 次采样取分位（[IMPLEMENTATION_STATUS](IMPLEMENTATION_STATUS.md#poc-进度)） |
| **NFR-2** 容量 | 4 表 25 字段、`search_log` 5760 行、`user_behavior` 2400 行 | [:253](spec/PRD-智能问数系统MVP.md#6-非功能需求) | [`db/init.sql`](../db/init.sql)（冻结 R-4）、[`db/expected.json`](../db/expected.json) | [`test_schema_provider.py:18`](../tests/test_schema_provider.py) 字段数 25 |
| **NFR-3** 安全 | 只读账号 + 闸门先于连接 + 注入防护 | [:254](spec/PRD-智能问数系统MVP.md#6-非功能需求) | [`db/02-reader.sh`](../db/02-reader.sh) 建 `reader`、[`sql_guard.py:82`](../app/core/sql_guard.py)、[`prompt_builder.py:63`](../app/core/prompt_builder.py) | [`test_schema_real.py:58`](../tests/test_schema_real.py) `test_reader_cannot_write`、[`test_ask_flow.py:25`](../tests/test_ask_flow.py) |
| **NFR-4** 成本 | ≤2k 输入 / 150 输出 token | [:255](spec/PRD-智能问数系统MVP.md#6-非功能需求) | [`llm_client.py:77`](../app/core/llm_client.py) 记账、[`ask.py:60`](../app/api/ask.py) `tokens` | 响应 `tokens` 字段 |
| **NFR-5** 可运维 | `/api/health` 三布尔 + JSON 行日志 | [:256](spec/PRD-智能问数系统MVP.md#6-非功能需求) | [`app/api/health.py:31`](../app/api/health.py) `@router.get("/api/health")`、[`:24`](../app/api/health.py) `_demo_data_ok`、[`app/core/logging.py`](../app/core/logging.py) | [`test_api_contract.py:107`](../tests/test_api_contract.py) 三键 |
| **NFR-6** 演示可用性 | compose + 两条命令；时区 `+08:00` | [:257](spec/PRD-智能问数系统MVP.md#6-非功能需求) | [`compose.yaml`](../compose.yaml) `command: --default-time-zone=+08:00` | 冷机复现；[POC-03](poc/POC-03-limits.md#结论) |
| **NFR-7** 可读性 | 面向业务人员、不出堆栈/表名 | [:258](spec/PRD-智能问数系统MVP.md#6-非功能需求) | [`errors.py:28`](../app/core/errors.py) `message_for()`、[`:32`](../app/core/errors.py) `hint_for()` | 人工走查 5 类错误（AC-10） |

---

## 表 C 接口契约索引（C1–C5）

| 契约 | 内容 | 位置 | 实现 | 契约测试 |
| --- | --- | --- | --- | --- |
| **C1** | `POST /api/ask` 请求/响应；成功 12 键 `ok/sql/columns/rows/row_count/truncated/chart/brief/assumed/elapsed_ms/tokens/retried`；失败 `{ok,error}` **不含 `sql`** | [§4.1 :189](spec/技术设计文档-智能问数系统.md#41-c1-主接口) | [`app/api/ask.py:59`](../app/api/ask.py) | [`test_api_contract.py:42`](../tests/test_api_contract.py) 12 键、[`:62`](../tests/test_api_contract.py) 422 |
| **C2** | 提示词结构：M-Schema + 25 中文标签 + 2–3 few-shot + 错误回灌 | [§4.2 :237](spec/技术设计文档-智能问数系统.md#42-c2-模型输出协议) | [`app/core/prompt_builder.py:63`](../app/core/prompt_builder.py)、[`app/core/schema_labels.py`](../app/core/schema_labels.py) | [`test_llm_client.py:92`](../tests/test_llm_client.py) 桩模式 |
| **C3** | 六道闸门 + `GuardResult` + 6 个 reason（`PARSE/MULTI/NOT_READ/UNKNOWN_TABLE/UNKNOWN_COLUMN/DANGEROUS_FUNC`） | [§4.3 :252](spec/技术设计文档-智能问数系统.md#43-c3-安全闸门) | [`app/core/sql_guard.py:26`](../app/core/sql_guard.py) `Reason`、[`:36`](../app/core/sql_guard.py) `GuardResult`、[`:82`](../app/core/sql_guard.py) `check()` | [`test_sql_guard.py:44`](../tests/test_sql_guard.py)、[`test_sql_guard_samples.py:162`](../tests/test_sql_guard_samples.py) |
| **C4** | 执行器：限流、超时（3024）、截断 1000、类型映射、中文标签 | [§4.4 :275](spec/技术设计文档-智能问数系统.md#44-c4-执行与截断) | [`app/core/executor.py:171`](../app/core/executor.py) `run()`、[`:156`](../app/core/executor.py) `_prepare()`、[`:114`](../app/core/executor.py) `_column_labels()`、[`:134`](../app/core/executor.py) `_type_of()` | [`test_executor_limits.py:75`](../tests/test_executor_limits.py) 3024、[`:134`](../tests/test_executor_limits.py) 1142、[`:170`](../tests/test_executor_limits.py) 截断 |
| **C5** | 选图规则：1×1→metric、日期+数值→line、类别+数值且≤20 行→bar、其它→table；`chart.x/y` 取 `columns[].name` | [§4.5 :284](spec/技术设计文档-智能问数系统.md#45-c5-图表选择) | [`app/core/chart_selector.py:13`](../app/core/chart_selector.py) `choose()` | [`test_chart_selector.py:15`](../tests/test_chart_selector.py)、[`:22`](../tests/test_chart_selector.py)、[`:33`](../tests/test_chart_selector.py)、[`:53`](../tests/test_chart_selector.py)、[`:65`](../tests/test_chart_selector.py) |

---

## 表 D 设计决策索引（D1–D7）

| 决策 | 选择 | 依据位置 | 兑现它的代码 | 被谁验证 |
| --- | --- | --- | --- | --- |
| **D1** | 选 AST 白名单 + 黑名单兜底（正则挡不住 `/*!50000 SLEEP(3) */`） | [§3 :177](spec/技术设计文档-智能问数系统.md#3-关键技术决策) | [`sql_guard.py:82`](../app/core/sql_guard.py) | [POC-02](poc/POC-02-guard.md#结论) |
| **D2** | 错误回灌重试 `MAX_SELF_RETRY=1` | [§3 :179](spec/技术设计文档-智能问数系统.md#3-关键技术决策) | [`ask.py:60`](../app/api/ask.py) `for attempt in range(...)` | [POC-04](poc/POC-04-model.md#结论) |
| **D3** | 后端规则引擎选图，不用模型 | [§3 :181](spec/技术设计文档-智能问数系统.md#3-关键技术决策) | [`chart_selector.py:13`](../app/core/chart_selector.py) | [POC-05](poc/POC-05-frontend.md#结论) |
| **D4** | 全量 M-Schema + 25 中文标签 + 2–3 few-shot（>20 表须改检索） | [§3 :182](spec/技术设计文档-智能问数系统.md#3-关键技术决策) | [`prompt_builder.py:63`](../app/core/prompt_builder.py)、[`schema_labels.py`](../app/core/schema_labels.py) | [POC-04](poc/POC-04-model.md#结论) 5/5 |
| **D5** | 启动期一次快照，不逐请求反射 | [§3](spec/技术设计文档-智能问数系统.md#3-关键技术决策) | [`schema_provider.py:81`](../app/core/schema_provider.py) `load_snapshot()`、[`:27`](../app/core/schema_provider.py) `SchemaSnapshot` | [`test_schema_provider.py:71`](../tests/test_schema_provider.py) 冻结 |
| **D6** | 不做多轮，只留 3 轮 SQL 调试 | [§3](spec/技术设计文档-智能问数系统.md#3-关键技术决策) | [`ask.py:23`](../app/api/ask.py) `session_id` | — |
| **D7** | 演示窗口校验 `MIN_DEMO_DAYS=5` | [§3](spec/技术设计文档-智能问数系统.md#3-关键技术决策) | [`schema_provider.py:119`](../app/core/schema_provider.py) `check_demo_window()`、[`health.py:24`](../app/api/health.py) `_demo_data_ok` | `curl /api/health` → `demo_data:true` |

决策演进记录：[`docs/adr/README.md`](adr/README.md#索引)。

---

## 表 E 开源仓库对标

技术文档 [§13 :480](spec/技术设计文档-智能问数系统.md#13-对标依据) 是唯一判据；下表把它拆成「抄哪一块 → 落到本仓库哪一行」。

| 开源项目 | 取什么 | 上游位置 | 本仓库对应实现 | 不取什么 |
| --- | --- | --- | --- | --- |
| [**dataease/SQLBot**](https://github.com/dataease/SQLBot)（7.2k★） | 三层防线：`check_sql_read` + 危险函数黑名单 + 只读账号 | `backend/apps/db/db.py` | [`sql_guard.py:82`](../app/core/sql_guard.py) 闸门 + [`db/02-reader.sh`](../db/02-reader.sh) 只读账号 | 多数据源路由、术语库、embedding 召回、MCP 集成 |
| [**dataease/SQLBot**](https://github.com/dataease/SQLBot) | `process_check` 11 步、条件不全也要出 SQL | `backend/templates/template.yaml` | [`ask.py:60`](../app/api/ask.py) 编排 + [`prompt_builder.py:63`](../app/core/prompt_builder.py) `assumed` | 同上 |
| [**dataease/SQLBot**](https://github.com/dataease/SQLBot) | **反面教训**：`DS_SPECIFIC_DANGEROUS_FUNCTIONS` 以 `ds.type` 为键，键写错静默失效 | `tests/test_postgres_denylist.py` | [`test_sql_guard_samples.py:170`](../tests/test_sql_guard_samples.py) 用真样本锁死漏杀 | — |
| [**vanna-ai/vanna**](https://github.com/vanna-ai/vanna)（23.8k★，已归档） | `generate_sql` → `get_sql_prompt` 的「示例 + DDL + 方言提示」结构 | `src/vanna/base/base.py` | [`prompt_builder.py:63`](../app/core/prompt_builder.py) | 检索式 RAG、`intermediate_sql` 执行路径 |

> 上游文件路径来自技术文档 §13 的记载（**仅文档描述**，未逐一 clone 核对）。要现场引用请先打开仓库确认路径仍有效。

---

## 表 F 已知限制与漏网

| 类别 | 内容 | 位置 | 现场怎么说 |
| --- | --- | --- | --- |
| **主动放弃** | `SELECT … FOR UPDATE` 之类不加锁读**能过闸门**，靠 `reader` 账号报 1142 兜底 | [§12 :449](spec/技术设计文档-智能问数系统.md#12-已知限制与未解项) | 说「已知漏网，第二层兜底」，**不许说已覆盖** |
| 主动放弃 | 多轮追问（O5） | [PRD :159](spec/PRD-智能问数系统MVP.md#5-功能需求) | 说「有意不做，留 `session_id` 调试键」 |
| 环境决定 | 时区只能靠 `command: --default-time-zone=+08:00`，`TZ=+08:00` 无效 | [§2.3](spec/技术设计文档-智能问数系统.md#23-初始化脚本的方言修正已落地) | 附实测 |
| 未覆盖风险 | L1–L8（明确不做/环境所限）、U1–U10（未解） | [§12 :449](spec/技术设计文档-智能问数系统.md#12-已知限制与未解项) | 逐条对号，不许混成「有意不做」 |

相关红线：[`AGENTS.md`](../AGENTS.md) §3 的 R-1（闸门拒绝不连库）、R-3（只用 `reader`）、R-9（真库断言必须连真库）。

---

## 维护约定

- 本文件**不在** `docs/spec/**` 只读范围内，可以改；但改完必须与 `docs/spec/` 对齐，冲突以 spec 为准。
- 行号会漂：改 `app/**` 或 `frontend/**` 后，本表里指向该文件的行号需同步复核（`grep -n` 一次即可）。
- 新增 FR/NFR/契约时，先在 spec 定稿，再回来加一行。
