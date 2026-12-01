# qa-system

智能问数系统 MVP。用自然语言提问，LLM 生成只读 SQL，经闸门校验后执行，出表格与图表。

**动手前先读 `AGENTS.md`** —— 它规定这一轮该做什么、不许做什么、跑什么命令算过。

## 怎么跑起来

```bash
cp .env.example .env          # 填 MYSQL_ROOT_PASSWORD 与模型 key
docker compose up -d          # 起 MySQL（3307），首次自动导入 db/init.sql
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
cd frontend && npm install && npm run dev   # 打开 http://localhost:5173
```

三句能直接问的话（题面原句）：

- `2024 年下载量前 10 的文献` → 7 行，柱状图
- `最近 7 天每天的检索次数` → 7 个日期点，折线图
- `按学科统计文献数量和平均下载量` → 8 个学科，柱状图

没有模型 key 时把 `.env` 的 `STUB_MODE` 设成 `1`，走桩模型，链路照样能演示。

## 流程

```
M0 POC ──► G0 闸门 ──► P0–P7 施工
```

- POC 代码落在 `app/` 的最终位置；一次性探测脚本放 `spike/`，可整删，不许被 `app/` import。
- G0 没过（POC 表里有「不能」或空着）不许开 P0。

## 目录

| 路径 | 说明 |
| --- | --- |
| `AGENTS.md` | 执行规范：分派、红线、验收命令 |
| `docs/spec/` | 唯一规格：PRD + 技术设计文档（只读） |
| `docs/poc/` | 五份 POC 记录，`POC-TEMPLATE.md` 是模板 |
| `db/init.sql` | 数据库初始化脚本（冻结，改它要走 `AGENTS.md` §10） |
| `db/expected.json` | 验收数字的唯一机器来源 |
| `spike/` | 一次性探测脚本，可删 |
| `app/` | 后端（FastAPI）：闸门、执行、提示词、图表规则 |
| `frontend/` | 前端（Vue3 + Vite + ECharts） |
| `tests/` | 单元 + 集成（`-m integration` 需真库） |

## 常用命令

```bash
cd db && sha256sum -c init.sha256     # init.sql 冻结校验
pytest -q -m "not integration"        # 单元，秒级
pytest -q                             # 全量，含连真库的集成用例
```

判据与期望值一律看 `db/expected.json` 与 `docs/spec/PRD-智能问数系统MVP.md` §8。

## 当前进度

| 阶段 | 状态 |
| --- | --- |
| M0 POC-01…POC-05 | ✅ 5/5 完成（结论均为「能」） |
| G0 闸门 | ✅ 通过（2026-12-01） |
| P0–P7 | ✅ 主干完成（`app/` 963 行、`frontend/src/` 515 行） |
| 测试 | ✅ 132 passed（含 21 条集成） |
| 演示脚本 | ✅ `docs/DEMO.md` + `scripts/precheck.sh` |
| 复盘讲稿（第 5 环） | ✅ `docs/REVIEW.md`（可改进点 + 扩展方向三级 + 追问应答） |
| 演示视频 | ⬜ 未录 |

进度变化时只改这张表，不要在本文件写别的结论。
