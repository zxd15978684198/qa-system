# qa-system

智能问数系统 MVP。用自然语言提问，LLM 生成只读 SQL，经闸门校验后执行，出表格与图表。

**动手前先读 `AGENTS.md`** —— 它规定这一轮该做什么、不许做什么、跑什么命令算过。

## 先 POC，再写产品

```
M0 POC ──► G0 闸门 ──► P0–P7 施工
```

- M0 的代码只放 `spike/`，可以整个删掉，不许被 `app/` import。
- G0 没过（POC 表里有「不能」或空着）不许开 P0。

## 目录

| 路径 | 说明 |
| --- | --- |
| `AGENTS.md` | 执行规范：分派、红线、验收命令 |
| `docs/spec/` | 唯一规格：PRD + 技术设计文档（只读） |
| `docs/poc/` | 五份 POC 记录，`POC-TEMPLATE.md` 是模板 |
| `db/init.sql` | 数据库初始化脚本（冻结，改它要走 `AGENTS.md` §10） |
| `db/expected.json` | 验收数字的唯一机器来源 |
| `spike/` | POC 代码，可删 |
| `app/` | 产品代码，只在认领的 P 步内新增 |

## 常用命令

```bash
cp .env.example .env          # 填密码与模型 key
docker compose up -d          # P0 之后才有 compose 文件
cd db && sha256sum -c init.sha256
pytest -q
```

判据与期望值一律看 `db/expected.json` 与 `docs/spec/PRD-智能问数系统MVP.md` §8。

## 当前进度

| 阶段 | 状态 |
| --- | --- |
| M0 POC-1…POC-5 | 未开始 |
| G0 闸门 | 未通过 |
| P0–P7 | 未开始 |

进度变化时只改这张表，不要在本文件写别的结论。
