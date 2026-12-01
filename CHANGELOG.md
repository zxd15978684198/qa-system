# CHANGELOG

## v0.3.0 — 2026-12-01

POC-01 跑通端到端最小闭环，`app/` 从空目录变成一条能跑的链路（`docs/poc/POC-01-loop.md` 有完整证据）。

- 新增 `compose.yaml`（repo 根）：`mysql:8.0`、`--default-time-zone=+08:00`、`LANG: C.UTF-8`、`--character-set-server=utf8mb4`、端口走 `.env`（本机 3306 被占用，实测用 3307）、挂 `db/init.sql`。
- 新增 `app/`：`config.py`、`core/{schema_labels,schema_provider,sql_guard,executor,chart_selector,llm_client}.py`、`api/{ask,health}.py`、`main.py`。
- 新增 `tests/`：闸门 20 条用例 + R-1 行为证据（闸门拒绝时 `executor.run` 未被调用），`pytest -q` → 27 passed。
- 新增 `requirements.txt`。
- `AGENTS.md` §1/§4 改为 **walking skeleton** 口径：POC-01 起代码落 `app/`（不再写五个互不相通的探针），桩模型让 POC-01/02/03/05 都不需要 key，模型排到最后（POC-04）。
- `db/expected.json`：S2 的 `rows_sum: 1005` 删除，改为 `distinct_dates: 7` + 说明——该合计随导入时刻变化（本次实测 1009），按用户 2026-12-01 的决定只断言日期点数。
- `docs/IMPLEMENTATION_STATUS.md`：阶段表、POC 表（改为 `POC-01…05`）、阻塞与下一步同步。

**POC-01 暴露、需要回填文档的三处**（文档只读，未擅自改）：

1. 导入字符集：缺 `LANG: C.UTF-8` 时 `init.sql` 里的中文会按 cp1252 写入，`HEX` 变成双重编码（`C3A4C2B8C2AD…`）→ 技术文档 §2.3 需补。
2. 端口：本机 3306 被占用，容器改 3307 → §2.3 需补「端口以 `.env` 为准」。
3. 闸门误杀：`ORDER BY 别名` 被第 4 道判成 `UNKNOWN_COLUMN`（20 条用例没覆盖）→ §4.3 需补「SELECT 别名集合排除」。

## v0.2.1 — 2026-12-01

自检发现并修掉三处**规范自己违规**的问题：

- `db/init.sha256` 原来只存哈希、没有文件名，`sha256sum -c` 永远报 `no properly formatted checksum lines found`（等于 R-4 的发现方式从未能工作）→ 改成标准 `hash  init.sql` 一行；已用 `git clone` 到临时目录复验通过。
- 新增 `.gitattributes`（`*.sql -text`、`*.sha256 -text`）：Windows 下 `core.autocrlf` 会把 `init.sql` 改成 CRLF，sha256 立刻失效。
- 改 `AGENTS.md` 三处措辞使其自洽：① §6「没有任何数字允许出现」→ 只禁**验收期望值**，时间盒与样本条数是过程参数；② §12 同步；③ §5 P1「读 25 字段」换成「读全部字段」（原文是验收数字，违反自己的规则）；④ G0 清单的 `grep app/` 在 `app/` 尚不存在时会报错，加 `2>/dev/null` 并注明此时自动通过。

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
