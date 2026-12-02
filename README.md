# qa-system

智能问数系统 MVP。用自然语言提问，LLM 生成只读 SQL，经闸门校验后执行，出表格与图表。

## 面试官请从这里看

按顺序看这 4 个，约 25 分钟能看完：

| # | 看什么 | 在哪 | 说明 |
| --- | --- | --- | --- |
| 1 | **演示视频（3 分 27 秒）** | [`docs/assets/演示视频.mp4`](docs/assets/演示视频.mp4) | 八段：讲链路 → 三张图表 → 三类边界（闸门拦写操作 / 非数据问题 / 空结果）→ 收尾讲已知盲区 |
| 2 | **需求与设计** | [`docs/spec/PRD-智能问数系统MVP.md`](docs/spec/PRD-智能问数系统MVP.md)、[`docs/spec/技术设计文档-智能问数系统.md`](docs/spec/技术设计文档-智能问数系统.md) | PRD 定验收（AC-1…AC-10），技术文档定接口契约（C1–C5）与决策（D1–D7） |
| 3 | **五个 POC 的实测结论** | [`docs/poc/`](docs/poc/) | 每个都写了「能 / 不能」+ 命令 + 真实输出，不是「应该可以」 |
| 4 | **AI 协作过程** | [`docs/AI-Coding-过程记录.md`](docs/AI-Coding-过程记录.md) | 八次被推翻、六个真实 bug、两处自我推翻——包括「我把时间口径交给了模型」这类失误 |

想直接看代码：[`app/`](app/) 后端 16 个模块 1121 行，[`frontend/src/`](frontend/src/) 前端 8 个文件 680 行，[`tests/`](tests/) 147 passed。

> 演示讲稿 [`docs/DEMO.md`](docs/DEMO.md) 与复盘讲稿 [`docs/REVIEW.md`](docs/REVIEW.md) 是**我自己的备考材料**（含现场话术与评分逻辑），不是给面试官看的，故不列入上表。

**动手改代码前先读 `AGENTS.md`** —— 它规定这一轮该做什么、不许做什么、跑什么命令算过。

## 怎么跑起来

```bash
cp .env.example .env          # 填 MYSQL_ROOT_PASSWORD 与模型 key
docker compose up -d          # 起 MySQL（3307），首次自动导入 db/init.sql
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
cd frontend && npm install && node node_modules/vite/bin/vite.js --host 127.0.0.1
```

> Windows 上不要用 `npm run dev` 配 `nohup`（npm 是 `.cmd`，会报 `%1 is not a valid Win32 application`），直接跑 `node node_modules/vite/bin/vite.js`。

三句能直接问的话（题面原句）：

- `2024 年下载量前 10 的文献` → 7 行，柱状图
- `最近 7 天每天的检索次数` → 7 个日期点，折线图
- `按学科统计文献数量和平均下载量` → 8 个学科，柱状图

没有模型 key 时把 `.env` 的 `STUB_MODE` 设成 `1`，走桩模型，链路照样能演示。

**重起容器后 `reader` 账号会丢**（`CREATE USER`/`GRANT` 不在 `db/init.sql` 里，见技术文档 §2.4），要手工补一次：

```sql
CREATE USER IF NOT EXISTS 'reader'@'%' IDENTIFIED BY '<READER_PASSWORD>';
GRANT SELECT ON askdata.* TO 'reader'@'%';
FLUSH PRIVILEGES;
```

## 流程

```
M0 POC ──► G0 闸门 ──► P0–P7 施工
```

- POC 代码落在 `app/` 的最终位置；一次性探测脚本放 `spike/`（当前为空，已移除），不许被 `app/` import。
- G0 没过（POC 表里有「不能」或空着）不许开 P0。

## 目录

| 路径 | 说明 |
| --- | --- |
| [`AGENTS.md`](AGENTS.md) | 执行规范：分派、红线（R-1…R-9）、验收命令 |
| [`docs/spec/`](docs/spec/) | 唯一规格：PRD + 技术设计文档（只读） |
| [`PRD-智能问数系统MVP.md`](docs/spec/PRD-智能问数系统MVP.md) | 需求与验收（AC-1…AC-10、前端交互 §5a） |
| [`技术设计文档-智能问数系统.md`](docs/spec/技术设计文档-智能问数系统.md) | 接口契约 C1–C5、决策 D1–D7、已知盲区 L1–L8 |
| [`docs/poc/`](docs/poc/) | 五份 POC 记录：[`POC-01-loop`](docs/poc/POC-01-loop.md)（端到端闭环）、[`POC-02-guard`](docs/poc/POC-02-guard.md)（闸门零误杀）、[`POC-03-limits`](docs/poc/POC-03-limits.md)（只读与超时）、[`POC-04-model`](docs/poc/POC-04-model.md)（真模型 5/5）、[`POC-05-frontend`](docs/poc/POC-05-frontend.md)（前端图表） |
| [`docs/DEMO.md`](docs/DEMO.md) | 现场演示讲稿（S1–S3 三句 + 边界三例 + 追问应答）—— **自用** |
| [`docs/REVIEW.md`](docs/REVIEW.md) | 复盘讲稿：可改进点、扩展方向、追问应答 —— **自用** |
| [`docs/AI-Coding-过程记录.md`](docs/AI-Coding-过程记录.md) | **AI 协作全过程**：八次被推翻、六个真实 bug、两处自我推翻 |
| [`docs/IMPLEMENTATION_STATUS.md`](docs/IMPLEMENTATION_STATUS.md) | 实施状态：各阶段产物与证据 |
| [`docs/assets/`](docs/assets/) | [演示视频](docs/assets/演示视频.mp4) 与实测截图 |
| [`docs/video/`](docs/video/) | 视频重做脚本（[`record_demo.py`](docs/video/record_demo.py) / [`build_video.py`](docs/video/build_video.py) / [`add_title.py`](docs/video/add_title.py)） |
| [`docs/voice/`](docs/voice/) | 配音稿（[`VOICEOVER.md`](docs/VOICEOVER.md)）、8 段 txt/srt 与 [`make_srt.py`](docs/voice/make_srt.py) |
| [`scripts/`](scripts/) | [`precheck.sh`](scripts/precheck.sh) 开录前七项检查 + [`precheck_ask.py`](scripts/precheck_ask.py) |
| [`db/init.sql`](db/init.sql) | 数据库初始化脚本（冻结，改它要走 `AGENTS.md` §10） |
| [`db/expected.json`](db/expected.json) | 验收数字的唯一机器来源 |
| [`compose.yaml`](compose.yaml) | MySQL 8.0 服务（3307，`--default-time-zone=+08:00`） |
| [`app/`](app/) | 后端（FastAPI）：闸门、执行、提示词、图表规则 |
| [`frontend/`](frontend/) | 前端（Vue3 + Vite + Naive UI + ECharts） |
| [`tests/`](tests/) | 单元 + 集成（`-m integration` 需真库） |
| [`CHANGELOG.md`](CHANGELOG.md) | 每个版本的改动记录 |

> [`docs/adr/README.md`](docs/adr/README.md) 记决策历史（D1–D7 哪条被 POC 推翻过），也值得一翻。

**标「自用」的是我的备考/制作材料，不是项目产物**：`docs/DEMO.md`（现场念的稿）、`docs/REVIEW.md`（复盘话术）、`docs/VOICEOVER.md` 与 `docs/voice/`（配音稿）、`docs/video/`（录屏脚本）。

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
| M0 POC-01…POC-05 | ✅ 5/5 完成（结论均为「能」，见 [`docs/poc/`](docs/poc/)） |
| G0 闸门 | ✅ 通过（2026-12-01，见 [`IMPLEMENTATION_STATUS.md`](docs/IMPLEMENTATION_STATUS.md)） |
| P0–P7 | ✅ 主干完成（[`app/`](app/) 1121 行 / 16 模块、[`frontend/src/`](frontend/src/) 680 行 / 8 文件） |
| 测试 | ✅ 147 passed（含 24 条集成），1220 行 |
| 演示脚本 | ✅ [`docs/DEMO.md`](docs/DEMO.md) + [`scripts/precheck.sh`](scripts/precheck.sh)（七项全绿） |
| 复盘讲稿（第 5 环） | ✅ [`docs/REVIEW.md`](docs/REVIEW.md)（可改进点 + 扩展方向三级 + 追问应答） |
| 演示视频 | ✅ [`docs/assets/演示视频.mp4`](docs/assets/演示视频.mp4)（3 分 27 秒 / 1280×800 / 6.2 MB） |

进度变化时只改这张表，不要在本文件写别的结论。
