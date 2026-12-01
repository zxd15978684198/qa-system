# 实施状态

> 每轮结束前更新。上下文存仓库，不存聊天。
> 规则：只记「事实 + 阻塞」，不记计划。**「进行中」超过一轮必须写清卡在哪。**

## 当前阶段

| 阶段 | 状态 | 产物 | 阻塞 |
| --- | --- | --- | --- |
| 01 规范 | ✅ 完成 | `AGENTS.md`、`docs/adr/README.md` | — |
| 02 审计 | ⏭ 跳过 | 无（无参考源码，对标结论见技术文档 §13） | — |
| 03 设计 | ✅ 完成 | `docs/spec/技术设计文档-智能问数系统.md`（485 行） | — |
| 04 POC 计划 | ✅ 完成 | `docs/poc/Phase0_PoC_Plan.md` | — |
| 04 POC 执行 | ✅ 完成（5/5） | 五份 `docs/poc/POC-0*.md` | — |
| G0 闸门 | ✅ 通过（2026-12-01） | 见下方 G0 打勾表 | — |
| 05 施工 P0–P7 | 🟡 进行中（P0–P7 主干已通，见下） | `app/`（15 个模块）、`frontend/`（8 个文件） | 无 |

## 施工进度（P0–P7）

| 步 | 状态 | 证据 |
| --- | --- | --- |
| P0 compose + 只读账号 + `/api/health` | ✅ | `curl /api/health` → `{"db":true,"model":true,"demo_data":false}` |
| P1 `SchemaProvider` | ✅ | 启动期读 25 字段；`schema_labels.py` 25 条中文标签 |
| P2 `sql_guard` 六道闸门 | ✅ | `tests/test_sql_guard.py` + `test_sql_guard_samples.py`（44 条样本 0 误杀 0 漏杀） |
| P3 `prompt_builder` + `llm_client` | ✅ | `app/core/prompt_builder.py`；POC-04 真模型 5/5 |
| P4 `executor` | ✅ | `tests/test_executor_limits.py`（3024 / 1142 / 截断 / 类型映射） |
| P5 `/api/ask` 编排 + 自修复一次 | ✅ | 三句端到端 7/7/8 行；`retried` 字段在响应里 |
| P6 `chart_selector` | ✅ | 三句分别得 bar / line / bar |
| P7 前端四件 | ✅ | `npm run build` 通过；Playwright 实测折线图与柱状图渲染正常 |

## POC 进度

| 实验 | 状态 | 结论 | 记录 |
| --- | --- | --- | --- |
| POC-01 端到端最小闭环 | ✅ 完成 | 能 | `docs/poc/POC-01-loop.md` |
| POC-02 闸门零误杀零漏杀 | ✅ 完成 | 能（44 条样本：21 放 / 23 拒，误杀 0、漏杀 0；修复前误杀 2） | `docs/poc/POC-02-guard.md` |
| POC-03 只读账号与超时 | ✅ 完成 | 能（3024 于 10.07 s 拿到；1142 拿到；截断 1500→1000 正确） | `docs/poc/POC-03-limits.md` |
| POC-04 真模型输出稳定性 | ✅ 完成 | 能（5/5 可解析可执行；三句端到端 7/7/8 行） | `docs/poc/POC-04-model.md` |
| POC-05 前端 proxy 与图表 | ✅ 完成 | 能（`npm run build` 765 ms；proxy 拿到 `chart.type=line`；四种分支渲染正确） | `docs/poc/POC-05-frontend.md` |

## G0 闸门（2026-12-01 逐条核）

| # | 判据 | 结果 | 证据 |
| --- | --- | --- | --- |
| 1 | `docs/poc/` 下五份记录齐全 | ✅ | `POC-01-loop.md` … `POC-05-frontend.md` |
| 2 | 每份结论后有「命令 + 真实输出」 | ✅ | 代码块数 10 / 18 / 35 / 8 / 27 |
| 3 | 结论只出现「能」或「不能」 | ✅ | 五份均为「能」，无「部分能」 |
| 4 | 写「不能」的已写明推翻哪条决策 | — | 无「不能」项 |
| 5 | `db/expected.json` 与实测一致 | ✅ | 14 项全 OK（表行数 4、字段数 5、S1 行数与序列、S2 日期点、S3 学科数与首行） |
| 6 | `git status` 干净、`app/` 无 spike 引用 | ✅ | 0 个未提交文件；`grep -rn spike app/` 无输出 |
| 7 | POC 表五行都有结论 | ✅ | 见上表 |

**G0 结论：通过，可开 P0。**

## 阻塞清单

| 阻塞项 | 影响 | 需要的动作 |
| --- | --- | --- |
| `.env` 未填模型 key | 只阻塞 POC-04 | 用户提供 key（A6 假设）；`STUB_MODE=1` 下 POC-01/02/03/05 全部可做 |

## 下一步

1. POC-02：用真实样本（含别名、CTE、`UNION` 与 6 类恶意 SQL）把 `sql_guard` 打出 0 误杀 0 漏杀；
2. POC-03：真实 `executor` 拿 3024 与 1142；
3. POC-05：vite + 图表；
4. POC-04：等 key；
5. 五份记录齐 → 过 G0 → 开 P0。

另：`docs/spec/技术设计文档-智能问数系统.md` §2.2/§2.3/§4.3 需要回填 POC-01 发现的三条（字符集、端口、别名引用），**文档只读，等用户确认**。

## 更新纪律

- 状态只写四种：`✅ 完成` / `🔶 进行中` / `⬜ 未开始` / `⛔ 阻塞`。
- 结论只写「能 / 不能」，不写「基本可用」。
- 每轮改完这张表再汇报，汇报里引用的数字必须与 `db/expected.json` 一致。
