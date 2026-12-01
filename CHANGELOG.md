# CHANGELOG

## v0.2.0 — 2026-12-01

按《通用项目开发提示词模板》的七步结构改造流程骨架（借骨架，不照搬轮次）。

- 新增 `docs/poc/Phase0_PoC_Plan.md`：五份 PoC 合一份，内含「计划 / Backlog / 验收」三块。
- 新增 `docs/adr/README.md`：**索引式** ADR——D1–D7 正文留在技术文档 §3，此处只登记索引与状态；只有 PoC 推翻决策时才新建 ADR 文件。
- 新增 `docs/IMPLEMENTATION_STATUS.md`：每轮更新的状态与阻塞表（上下文存仓库，不存聊天）。
- `AGENTS.md` 增加：证据等级三档（`实测已验证` / `仅文档描述` / `推断`）、红线 R-8「不许伪造通过」、G0 闸门打勾清单。
- 明确 **跳过**模板的第 02 轮（源码审计）：本项目无参考源码，对标结论已在技术文档 §13。

## v0.1.0 — 2026-12-01

按 POC 先行的思路建仓。

- `AGENTS.md`：11 节 + 7 条红线，只做分派/约束/验证，不复制 PRD 与技术文档的内容。
- `db/init.sql`（冻结，附 `init.sha256`）、`db/expected.json`（验收常量的唯一机器来源）。
- `docs/spec/`：PRD 与技术设计文档副本（只读）。
- `docs/poc/POC-TEMPLATE.md`、`README.md`、`.env.example`、`.gitignore`。
