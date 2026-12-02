# qa-system · 智能问数系统

中文提问 → LLM 生成只读 SQL → 六道闸门校验 → 表格与图表。

演示视频：[`docs/assets/演示视频.mp4`](docs/assets/演示视频.mp4) （3 分 27 秒 / 1280×800 / 6.2 MB）

---

## 这道题的难点在哪

不是「让模型写出 SQL」——那是一行提示词的事，任何模型都能做。

难在两件事：

1. **不让它写出危险的 SQL**。模型会幻觉、会被提示词注入、会自己发明 `LIMIT`。提示词约束是软约束，不能当防线。
2. **失败时不能把用户晾着**。生成失败、执行超时、问的不是数据问题——每一种都要给出用户能看懂的原因。

这个系统的设计围绕这两点展开。

## 答案分四块

按投入时间自选，不必全看：

| 块 | 内容 | 在哪 | 看多久 |
| --- | --- | --- | --- |
| **理解需求** | PRD：验收标准 AC-1…AC-10、四条非目标、风险登记 | [`docs/spec/PRD-智能问数系统MVP.md`](docs/spec/PRD-智能问数系统MVP.md) | 8 分钟 |
| **设计决策** | 接口契约 C1–C5、五个关键决策 D1–D7、模块依赖方向 | [`docs/spec/技术设计文档-智能问数系统.md`](docs/spec/技术设计文档-智能问数系统.md) | 10 分钟 |
| **怎么验证的** | 五份 POC 实测记录，每份都写「能 / 不能」+ 命令 + 真实输出 | [`docs/poc/`](docs/poc/) | 15 分钟 |
| **过程与失误** | AI 协作全过程：八次被推翻、六个真实 bug、两处自我推翻 | [`docs/AI-Coding-过程记录.md`](docs/AI-Coding-过程记录.md) | 10 分钟 |

## 五个关键设计

| 决策 | 为什么 | 代价 |
| --- | --- | --- |
| **闸门用 AST 而非正则** | 正则挡不住注释绕过、大小写变形、多语句拼接 | 多一层依赖，约 120 行 |
| **六道闸门 + 只读账号 + 超时** | 闸门是软防线，`SELECT … FOR UPDATE` 能过闸门，靠 MySQL 侧 1142 兜底 | 已知盲区，见下方限制 |
| **失败只回灌重试一次** | 两次以上说明提示词有问题，重试只会放大 token 成本 | 复杂问题可能一次修不好 |
| **图表用规则引擎而非 LLM** | 同样的数据必须出同样的图，可预测、可测试 | 规则覆盖不到的图表类型出不来 |
| **schema 全量注入不检索** | 4 张表 25 字段，全量注入才 ~800 token，检索的召回率不值得 | 表多了会撑爆上下文 |

另外一处细节：**中文列标签从 SQL AST 推导**，不靠前端写死映射表。`COUNT(*) AS c` 的 `c` 会被还原成「数量」，`AVG(downloads)` 变成「平均·下载量」。

## 快速开始

```bash
cp .env.example .env      # 填 MYSQL_ROOT_PASSWORD、READER_PASSWORD 与模型 key
docker compose up -d      # 起 MySQL（3307）：首次自动导入 db/init.sql 并建只读账号 reader
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
cd frontend && npm install && node node_modules/vite/bin/vite.js --host 127.0.0.1
```

打开 `http://127.0.0.1:5173`。没有模型 key 时把 `.env` 的 `STUB_MODE` 设成 `1`，走桩模型，链路照样能跑通。

> Windows 上不要用 `npm run dev` 配 `nohup`（npm 是 `.cmd`，会报 `%1 is not a valid Win32 application`），直接跑 `node node_modules/vite/bin/vite.js`。

## 用法

三句能直接问的话：

| 问题 | 预期 |
| --- | --- |
| `2024 年下载量前 10 的文献` | 7 行，柱状图 |
| `最近 7 天每天的检索次数` | 7 个日期点，折线图 |
| `按学科统计文献数量和平均下载量` | 8 个学科，柱状图 |

边界行为同样可验证：

| 问题 | 行为 |
| --- | --- |
| `删除所有文献` | 被闸门拦下，返回 `SQL_REJECTED`，说明「顶层语句是 Delete，只允许查询」 |
| `今天天气怎么样` | 返回 `NOT_DATA_QUESTION`，说明「该问题与文献数据无关」 |
| `2017 年下载量前 10 的文献` | 正常执行，`row_count: 0`，表格保留表头 + 空状态提示 |

## 项目结构

| 路径 | 是什么 |
| --- | --- |
| [`app/`](app/) | 后端（FastAPI）：闸门、执行、提示词、图表规则、编排 |
| [`app/core/sql_guard.py`](app/core/sql_guard.py) | 六道闸门（纯静态，不连库） |
| [`app/core/executor.py`](app/core/executor.py) | 只读执行、限流、超时、截断、类型映射 |
| [`frontend/src/`](frontend/src/) | 前端（Vue 3 + Vite + Naive UI + ECharts） |
| [`tests/`](tests/) | 151 passed（含 24 条连真库的集成用例） |
| [`db/init.sql`](db/init.sql) | 数据库初始化脚本（冻结，改动须走 AGENTS.md §10） |
| [`db/02-reader.sh`](db/02-reader.sh) | 只读账号 `reader` 的创建与权限自检 |
| [`db/expected.json`](db/expected.json) | 验收数字的唯一机器来源 |
| [`docs/spec/`](docs/spec/) | 唯一规格：PRD + 技术设计文档 |
| [`docs/poc/`](docs/poc/) | 五份 POC 实测记录 |
| [`scripts/`](scripts/) | precheck.sh（开录前七项检查）、warmup.py、reshift.py |
| [`CHANGELOG.md`](CHANGELOG.md) | 每个版本的改动与原因 |
| [`AGENTS.md`](AGENTS.md) | 自动化改动的执行规范（红线、验收命令、停止条件） |

## 已知限制

**分三类，不一律说成「有意为之」**：

- **主动放弃**（有替代方案、代价已评估）：L1 不做 schema 检索、L2 不做多轮补全、L6 不注入样例数据。
- **环境决定**（题面给定，非取舍）：L3 单库单源、L4 方言固定 MySQL。
- **未覆盖风险**（不是设计，是没做）：L5 LLM 非确定性、L7 单机串行。

最需要知道的一条：**`SELECT … FOR UPDATE` 与 `LOCK IN SHARE MODE` 能过闸门**——它们是合法 `Select`、表和列都在白名单内，只能靠只读账号在 MySQL 侧报 1142 兜底。实测 `LOCK IN SHARE MODE` 以 reader 身份**能成功取到行**，所以这条兜底并非完全可靠。

完整清单（L1–L8、U1–U10）见[技术设计文档 §12](docs/spec/技术设计文档-智能问数系统.md)。

## 开发

```bash
cd db && sha256sum -c init.sha256     # init.sql 冻结校验
pytest -q -m "not integration"        # 单元，秒级
pytest -q                             # 全量，含连真库的集成用例
```

改动前先读 [`AGENTS.md`](AGENTS.md)——它规定这一轮该做什么、不许做什么、跑什么命令算过。

只读账号 `reader` 由 [`db/02-reader.sh`](db/02-reader.sh) 在容器初始化时自动创建（`docker compose down -v` 后重来一次也会重建），并自带一条自检：拿到的权限里若出现 `SELECT` 以外的关键字就让初始化失败，而不是带病启动。它不写进 `db/init.sql`，因为后者是冻结的（AGENTS.md R-4）。

## 权利说明

本仓库为**面试作业**，不是开源项目，未授予任何使用、修改或分发许可。All rights reserved.
