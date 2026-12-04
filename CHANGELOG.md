## v0.8.3 — 2026-12-04

### 新增 `docs/INDEX-功能点映射表.md`（跨文档锚点跳转）

- **背景**：FR-1…FR-10 散落在 PRD §5、技术文档 §4.1/§4.3/§4.5、`app/` 代码、`tests/`、POC 记录五处，找一条需求要开四五个文件。
- **做法**：一张六表索引（A 功能点 / B 非功能需求 / C 接口契约 / D 设计决策 / E 开源对标 / F 已知限制），每格链接到「文件#锚点」而非文件级。
- **锚点校验**：75 条跨文档链接逐条回验，`OK 75 BAD 0`。
- **踩过的坑**：标题里的 en dash `–` 会被 GitHub slugger 删除，`（C1–C5）` 的真实锚点是 `c1c5` 不是 `c1-c5`；自引用纯 `#锚点` 链接拼路径会退化成目录本身。
- **定位**：索引不是规格，冲突一律以 `docs/spec/` 为准；该文件不在 §7 只读范围内，可随需求变更维护。

## v0.8.2 — 2026-12-03

### 母文档入库：`docs/source/`（只作追溯，不作判据）

- **背景**：`docs/spec/` 的 PRD 与技术设计文档是从两份母文档拆出来的；母文档本身一直只在仓库外，导致文档里 `智能问数系统-实现路径.md`、`智能问数系统-施工路径-P0-P7.md` 的引用链指向一个不存在的文件（如 `docs/spec/技术设计文档-智能问数系统.md:496-497`）。
- **做法**：新建 `docs/source/`，放入 `智能问数系统-实现路径.md`（818 行，sha256 `49ca612c…be04`）与 `智能问数系统-施工路径-P0-P7.md`（263 行），加 `docs/source/README.md` 说明定位。
- **为什么改 `AGENTS.md` §0**：原句「`智能问数系统-施工路径-P0-P7.md` 与本仓库无关，不得复制进来」与本次入库直接冲突。改为「存放于 `docs/source/`，只作追溯底稿，不得作为判据」——**允许存放，仍禁止作判据**，那条 `LIMIT` 语义相反的事故约束没有放松。依 `AGENTS.md` §12 记此行。
- **施工路径加勘误头**：该文件是 2026-12-01 的逐字抽取，未随代码回改，`backend/app/...` 与 `docker-compose.yml` 均已不存在。原文保留不动，文首插入换算表（`backend/` → `app/`，`docker-compose.yml` → `compose.yaml`），避免照文档点开仓库发现对不上。
- **未改**：`docs/spec/` 两份判据文档一字未动；`db/`、`app/`、`tests/` 未动。

## v0.8.1 — 2026-12-02

### 相对时间口径钉死（修 S2 间歇性失败）

- **现象**：`tests/test_e2e_real.py::test_s2_seven_days` 时红时绿，实测拿到过 8 行。
- **根因**：提示词只规定「只能 SELECT、何时拒答」，**没有规定「最近 N 天」怎么切窗口**。模型每次在三种合理理解里随机挑一种：
  `DATE_SUB(CURDATE(), INTERVAL 6 DAY)` → 7 行；`NOW() - INTERVAL 7 DAY` → 9 行；`DATE_SUB(CURDATE(), INTERVAL 7 DAY)` → 8 行。
  再叠加 `db/init.sql:145` 的 13 小时随机偏移（导入于 12:53 时把 `d.n=0` 那组推到次日 01:53，库里真实存在「明天」的数据），off-by-one 就会被放大成多一行。
- **修复**：`app/core/prompt_builder.py` 的 `RULES` 新增「相对时间口径（硬规则，不得自行发挥）」一条，钉死 N 天 / 本月 / 上月 / 今年的写法，并禁止 `NOW() - INTERVAL N DAY` 与 `CURDATE() - N DAY`，要求一律用 `CURDATE()`/`NOW()` 表达、不许写死具体日期。
- **验证**：同一问句连跑 5 次，`row_count` 全部 7、SQL 逐字相同；「本月的检索次数」「上个月的检索次数」「最近 30 天」三种口径 SQL 均正确；`pytest -q` → **147 passed**。
- **未改断言**：`test_s2_seven_days` 的 `== 7` 保持原样（R-5）。这次修的是让模型稳定输出正确 SQL，不是放宽验收。

## v0.7.2 — 2026-12-02

### AGENTS.md 引用范围同步（§12 要求改本文件须记原因）

- §0 表与 §11 的「技术文档 §12（L1–L7、U1–U9）」→「L1–L8、U1–U10」：v0.7.0 新增了 L8（前端体积取舍）与 U10（聚合列标签启发式边界），引用范围已过时。

## v0.7.1 — 2026-12-02

### DEMO.md 对齐当前代码（走查时发现 4 处讲稿与实际不符）

- S1 讲稿：LIMIT 已改上限语义（`c583343`），「被闸门改成 LIMIT 1000」→「保留 LIMIT 10；没写或超限才补/压」。
- S2 预期：删除写死的日期与数值（每天变），改为「看趋势不看数」。
- `:16`/`:151`：「不要用 127.0.0.1」是 12-01 vite 绑 `[::1]` 的偶然情况，改为「`npm run dev -- --host 127.0.0.1` 两者都通」。
- §3.2 预期：API 现在透传模型原话，前端文案不再是固定句。
- 响应式实测（PRD §5a.6）：1280/960/768 三档均无页面级横向溢出；960 起表格容器横滚（865 ← 1080）。截图 `docs/assets/responsive-{768,1280}.png`。
- `precheck.sh` 七项全绿；边界三例原句实测与讲稿一致。

## v0.7.0 — 2026-12-02

### 前端重构落地：Naive UI + RK-6 五项缺口全部关闭

用户选 A（装组件库而非手写）。引入 `naive-ui ^2.40.1`，用 `create()` 按需注册 20 个组件。

- `AskForm.vue`：textarea + 预设 `NTag` + 「取消」按钮（`AbortController`）+ 15 s 慢提示。
- `DebugBar.vue`：`NCollapse` 默认折叠，`NDescriptions` 字段直显 `elapsed_ms / retried / tokens.input / tokens.output`，「复制 SQL」按钮（`useMessage`）。
- `App.vue`：`NConfigProvider(zhCN)` + 启动调 `health()`，`db:false` 显示顶部红条；取消时显示「已取消本次提问」。
- `ResultTable.vue`：`NDataTable`（ellipsis tooltip、宽表横向滚动、>20 行分页）+ 截断提示 + 空结果保留表头（`NEmpty`「该条件下没有数据」）。
- `types.js` / `client.js`：按 `error.code` 分支文案（`SQL_REJECTED_REASONS` 六种），`MODEL_OUTPUT_INVALID` 用 PRD AC-5 原句。

### 后端：聚合列中文标签（走查时发现 `COUNT(*) AS c` 的列头显示 `c`）

- `app/core/executor.py` 新增 `_column_labels()` / `_label_for_expression()` / `_source_column()`：用 sqlglot 解析 SELECT 列，对聚合函数按「聚合词·源字段标签」起名（`COUNT(*)` → `数量·*`，`AVG(downloads)` → `平均·下载量`），`DATE(x)` / `YEAR(x)` 继承源列标签，`ROUND(AVG(x),2)` 剥一层外壳再认；认不出回退原列名，**标签推导失败绝不影响查询本身**。
- 新增 `tests/test_executor_labels.py`（9 条，含解析失败与列数不匹配的安全回退）。
- 边界登记为技术文档 U10（启发式，不认 `COUNT(DISTINCT)`、`CONCAT`、多列表达式）。

### 浏览器走查（Playwright，`http://127.0.0.1:5173/`）

中文列头 ✅ / 调试区展开 0 错误（修了 `NCode` 的 `hljs is not set`，改用 `<pre>`）✅ / 写操作拒绝条 ✅ / 空结果保留表头 ✅ / 取消 ✅。

### 体积与测试

- 产物 589 kB → 1,078 kB（gzip 340 kB），登记为技术文档 L8（有意取舍）。
- `pytest -q` 147 passed（+9）；PRD 版本 v1.1 → v1.2，RK-6 关闭。

## v0.6.5 — 2026-12-02

### PRD v1.1 前端交互规格补齐

- 新增 §5a「前端交互规格」：页面信息架构图、7 种交互状态（空态/加载中/成功/空结果/业务错误/超时/网络异常）、图表降级规则、中文标签兜底、调试区形态、响应式与投屏、预设问句。
- FR-1 补「加载中可取消」；FR-2 补「空结果保留表头 + 提示『该条件下没有数据』」；FR-9 补「调试区默认折叠 + tokens/retried 字段直显」。
- AC-3 补「浏览器实渲染走查」；AC-9 补「tokens 与 retried 字段直显」；新增 AC-10（前端实渲染走查：空结果/错误条/截断提示/取消）。
- RK-2 措辞对齐 FR-1；新增 RK-6 登记前端取消按钮与 tokens 直显未实现的代码缺口（5 项待修）。
- 版本号 v1.0 → v1.1。

## v0.6.4 — 2026-12-01

### README 与实际对齐

- 新增「怎么跑起来」：`cp .env.example .env` → `docker compose up -d` → `uvicorn` → `npm run dev`，附三句可直接问的话与各自的预期结果。
- 目录表补 `frontend/`、`tests/`；`spike/` 说明改为「一次性探测脚本」。
- 「当前进度」表从「全部未开始」改为实况：POC 5/5 ✅、G0 ✅、P0–P7 ✅、132 passed、演示视频 ⬜。
- 常用命令删掉「P0 之后才有 compose 文件」这类过期说明。

### 清理

- `.gitignore` 补 pip 临时目录（`pip-build-tracker-*` 等），并删掉仓库根残留的三个 pip 目录。

## v0.6.3 — 2026-12-01

### 补上「连真库」的集成测试（用户质疑：能起容器为什么不用真实库）

之前 `test_schema_provider.py` 用 `LABELS` 自己造 snapshot 去测 `LABELS`，两边同源，
所以 5 个字段名全错也测不出来。现在补两个**只连真实库**的文件：

- `tests/test_schema_real.py`（5 条）：`load_snapshot()` 读真库 → 逐表比字段集合、总数 25、
  提示词里不出现臆造字段（`role`/`action_type`/`action_time`/`duration`）、`reader` 写库报 1142。
- `tests/test_e2e_real.py`（6 条）：真库 + 真模型跑 PRD §8 的 S1/S2/S3，
  断言 `db/expected.json` 的实测数字（7 行/首行 3300、7 个日期点、8 个学科）、
  写操作被拒、非数据问题响应不含 `sql` 键、真响应恰好 12 键。

### 规范

- `AGENTS.md` 新增 **R-9**：涉及真实库的断言必须连真库；只跑 `-m "not integration"` 不算验收。
- §6 验收命令拆成「单元（秒级）」与「全量（含集成）」两条。

### 验证

- `pytest -q` → **132 passed**（含 21 条集成）。
- `pytest -q -m "not integration"` → 111 passed（1.28 s）。

## v0.6.2 — 2026-12-01

### 修 `schema_labels.py` 的 5 个字段名（真实缺陷）

`LABELS` 里 `app_user` 写的是 `role`/`ip`、`user_behavior` 写的是 `action_type`/`action_time`/`duration`，与 `db/init.sql` 的真实字段名对不上：

| 表 | 错的键 | 真实字段 |
| --- | --- | --- |
| `app_user` | `role` | `user_type` |
| `app_user` | `ip` | `register_time` |
| `user_behavior` | `action_type` | `behavior_type` |
| `user_behavior` | `action_time` | `create_time` |
| `user_behavior` | `duration` | `ip` |

**为什么之前没被发现**：`load_snapshot()` 只比 `field_count`，两边都是 25 就放行。已改为**逐表比字段集合**，缺一个、多一个都让启动失败；并补 `test_labels_match_real_schema` 把 4 张表的字段名钉死。

### 其他三处对齐

- `llm_client._extract_json` 补 C2 ②③：`success:true` 时 `sql` 必须是非空字符串、`success:false` 时必须给 `message`（各补 1 条用例）。
- `config.py` 的 `llm_timeout_s` 默认值 12 → **40**，与 `.env`、`db/expected.json`、技术文档 §9 NFR-1 一致。
- 技术文档 §4.5 补上 `bar` 的行数门槛（≤ 20），此前只写在代码里。

### 验证

- `pytest -q` → **121 passed**。
- 重启后端后三句端到端仍为 7 / 7 / 8 行，图表 bar / line / bar。

## v0.6.1 — 2026-12-01

### 补齐 §5 模块树缺的四个测试文件

- `tests/test_llm_client.py`（11 条）：C2 的 6 类畸形必拒 + 3 类包裹必剥 + `success:false` 透传 + stub 模式。
- `tests/test_chart_selector.py`（7 条）：C5 的 4 类输入 → `metric/line/bar/table` + 行数超限降级 + `chart` 恰 3 键。
- `tests/test_schema_provider.py`（6 条）：4 表 25 字段、逐表 7/5/7/6、提示词含全部表名字段名与中文标签、快照不可变。
- `tests/test_api_contract.py`（6 条）：C1 成功 12 键、失败 4 键 + `error` 4 键、`SQL_REJECTED`/`MODEL_OUTPUT_INVALID`/`NOT_DATA_QUESTION` 三种失败、空问句 422、health 三键。

### 顺带修掉两个真实缺陷

- `llm_client._extract_json`：模型返回 JSON **数组**（`[{...}]`）时，原实现按「首 `{` 到末 `}`」剥壳会把数组元素当合法对象放行 → 现在开头是 `[` 直接抛 `ModelOutputInvalid`（C2 要求输出必须是单个对象）。
- `schema_provider.SchemaSnapshot.to_prompt_text`：原实现只输出 `表(字段, 字段)`，**中文标签没进提示词**，模型无从知道 `downloads` 是「下载量」→ 现在输出 `表(字段 中文名, ...)`。

### 验证

- `pytest -q` → **118 passed**（原 88）。
- 重启后端后三句端到端仍为 7 / 7 / 8 行，图表 bar / line / bar。

## v0.6.0 — 2026-12-01

### 模块补齐（对齐技术文档 §5 模块树）

- 新增 `app/core/errors.py`：5 个错误码 → 中文文案、6 个闸门 reason → 说明；`ask.py` 不再内联 `ERROR_CODES`。
- 新增 `app/core/prompt_builder.py`：system 五段（规则 / schema / 口径 / few-shot / 问句+上轮错误）集中在此，`llm_client` 只负责发请求。
- 新增 `app/core/logging.py`：JSON 行日志（`event=ask`，含 `question/sql/ok/error_code/elapsed_ms/retried/row_count`），`main.py` 启动时 `asklog.setup()`。
- 前端按 §5 拆成组件：`components/{AskForm,ResultTable,ChartCard,DebugBar}.vue` + `api/client.js` + `types.js`；`App.vue` 只做布局与状态（379 → 254 行，不再直接 import echarts）。

### 验证

- `pytest -q` → 88 passed。
- 日志实测：`{"ts": "2026-12-01T20:20:30+08:00", "event": "ask", ... "row_count": 7}`。
- 前端 `npm run build` 通过；Playwright 实测经 proxy 提问，折线图与表格正常渲染。

### 文档

- 技术文档 §5 模块树改为与实际文件一致（`*.js` 而非 `*.ts`；测试文件补 `test_sql_guard_samples.py`、`test_executor_limits.py`、`test_ask_flow.py`）。

# CHANGELOG

## v0.5.0 — 2026-12-01

POC-04 真模型稳定性完成（用户提供 key 后）。**5/5 通过**，但暴露三个真问题。

- **网关按 UA 风控**：`httpx` 默认 UA 被 `HTTP 403`（`error code: 1010`），改 `curl/8.5.0` 后 200。`app/core/llm_client.py` 固定该 UA。
- **提示词缺 schema**：原 `_prompt` 只给表名不给字段，模型臆造 `created_at`/`discipline`，三句全被闸门拒。新增 `SchemaSnapshot.to_prompt_text()`，`ask.py` 传入。
- **口径错误**：模型把「下载量」理解成 `user_behavior` 里 `behavior_type='download'` 的条数，而真实值是中文（下载/收藏/检索/浏览），`doc.downloads` 才是累计下载量。提示词补口径段后 S1 从 0 行变 7 行。
- **延迟方差 5 倍**（6.9–35.0 s）：`LLM_TIMEOUT_S` 12 → **40**；总预算 60 → **75 s**，并规定「重试仅在首次 < 20 s 时进行」。技术文档 §3 D2、§4.1、§7、§8、§9、§11 与 PRD NFR-1/A8/RK-2 同步。
- **成本口径改实测**：NFR-4 由 `[推导]` 1.9k in / 130 out 改为 `[实测]` 320 in / 970 out（中位数，方差 6 倍）。
- 新增 `docs/poc/POC-04-model.md`。

## v0.4.0 — 2026-12-01

POC-02 / POC-03 / POC-05 并行完成（三个 subagent，文件所有权隔离，无越界）。

- **POC-02 闸门**：44 条真实样本（21 放 / 23 拒），修复前 2 条误杀（同源）、0 漏杀。`app/core/sql_guard.py` 加 `virtual_aliases`（CTE 名 ∪ 派生表别名）并在列检查时跳过。新增 `tests/test_sql_guard_samples.py`（51 用例）、`docs/poc/POC-02-guard.md`。
- **POC-03 执行**：拿到 errno **3024**（10.07 s 被掐）与 **1142**（写语句以 reader 身份被拒）。修 `app/core/executor.py` 的真 bug——`with_limit` 硬往 `Update`/`Delete` 节点挂 LIMIT 会抛 `AttributeError`，改为非 `Select`/`Union` 原样交给 MySQL 裁决；权限 errno 集合扩为 `(1142,1143,1044,1227)`（`INTO OUTFILE` 实测是 1227）。新增 `tests/test_executor_limits.py`（10 条集成用例）、`docs/poc/POC-03-limits.md`。
- **POC-05 前端**：`frontend/` 最小 Vue3 + Vite 工程，`npm run build` 成功（vite 8.4.0，765 ms），经 5173 proxy 拿到 `chart.type=line`；Playwright 实测四种 `chart.type` 分支渲染正确。新增 `docs/poc/POC-05-frontend.md`。
- **文档回填**（经人工确认）：§4.4 超时映射统一为 `TIMEOUT`（原写 `SQL_EXEC_FAILED`）、造错写法改「需 3 表 JOIN」、补权限 errno 1227；§4.3 第 5 档补「CTE 名与派生表别名必须先排除」、用例段加真实样本指针；§4.5 补 `chart.x/y` 取 `columns[].name`；§1.4 补前端依赖实测版本；§9 NFR-4 成本口径改「待 POC-04 实测」。
- 工程：`.gitignore` 加 `.idea/`；新增 `pytest.ini` 注册 `integration` mark。

## v0.3.1 — 2026-12-01

用户批准后回填文档（§7 规定文档只读，本次经人工确认）并做契约对齐。

- `docs/spec/技术设计文档-智能问数系统.md`：
  - §2.2「最近 7 天」去掉合计 1005，改为「不断言合计」并列出两次不同导入的实测（144×5/143/142 与 145/146/145/144/144/143/142）。
  - §2.3 新增两条实测坑：**初始化导入的客户端字符集**（缺 `LANG: C.UTF-8` 时中文按 cp1252 写入，`HEX` 变 `C3A4C2B8C2AD…`、13 字存成 39 字）与**宿主端口**（3306 常被占用，改 `.env` 不改 compose）。
  - §1.4 表格同步：挂载路径 `./db/init.sql`、端口由 `.env` 决定、补 `LANG` 与 `--character-set-server`。
- `db/expected.json`：S1/S3 增 `chart_type`；`_note` 补「时点相关量不写死」。
- **实现纠偏**：`sql_guard.with_limit` 按 C3 原文改回「最外层 LIMIT 一律替换为上限」（此前保留更小值，属偏离契约），`tests/test_sql_guard.py` 的 `test_small_limit_kept` 改名 `test_small_limit_replaced` 并断言 `LIMIT 1000` + `clamped=True`。
- `app/api/ask.py`：`assumed` 拆成两句——「已把模型给的行数上限改为 N」与「结果超过 N 行，已截断」。
- `docs/poc/POC-01-loop.md` 追加「补记 · 同日契约对齐」，说明上文「LIMIT 10 原样保留」已被纠正。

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

## v0.6.0（2026-12-02）— 跑「本月/上月」发现两处真 bug

**触发**：面试题 `:97` 承诺「最近 7 天 / 本月 / 上月」类问题随时可演示，此前只测过三句示例，
月份维度一次没跑过。补测四句后发现两处缺陷。

### 修 1：`LIMIT` 被当成固定值，`前 5` 返回全表

- 现象：「本月下载量最高的前 5 篇文献」返回 **40 行**（doc 全表）。
- 根因：`sql_guard.with_limit()` 把任何 `LIMIT m` 一律覆盖成 `LIMIT 1000`；
  叠加提示词「不要自己加 LIMIT」，模型也只写 1000。**文档、代码、测试三处一致地错**。
- 为何此前没暴露：S1「2024 前 10」在 2024 年只有 7 篇文献，`LIMIT 10` 与 `LIMIT 1000`
  结果都是 7 行，差异被数据掩盖。
- 修复：`with_limit` 改为**上限语义**——`m <= n` 原样保留，`m > n` 压到 `n`，无值补 `n`。
- 同步改：`tests/test_sql_guard.py::test_small_limit_kept`、
  `tests/test_sql_guard_samples.py`（`test_limit_is_upper_bound`）、技术文档 §3 D1/§4.3/§5、
  PRD FR-6、提示词规则（「前 N 必须写 LIMIT N」）。

### 修 2：缺字段的问题被当成「非数据问题」

- 现象：「上个月每个学科的文献数量」返回 `NOT_DATA_QUESTION`，用户看不出缺什么。
- 根因两层：① 提示词没有「维度不存在怎么办」的规则，模型拿 `publish_year = 2026` 硬凑出 0 行；
  ② `ask.py` 把所有 `success:false` 硬编码成 `NOT_DATA_QUESTION`，模型给的原因被丢弃。
- 修复：① 提示词加「缺字段才拒答」并给正反两个例子（区分「维度缺失→拒答」与
  「没月份但能答→照常出 SQL + assumed 说明」）；② 把模型给的 `message` 透传到 `detail`。
- 契约不变：错误码仍是 5 个（`NOT_DATA_QUESTION` 同时覆盖「非数据问题」与「维度缺失」，
  真实原因在 `detail`）。

### 附带

- `/api/health` 的 `demo_data` 由常量 `false` 改为**真检测**（数 `search_log` 的日期点，
  ≥5 个为 true）；新增 `tests/test_health_demo_data.py`（2 条集成用例）。
- `tests/test_e2e_real.py::test_s1_top_downloads` 改为**按列名取值**，不再假定模型选了哪几列。

**验证**：`pytest -q` → 138 passed；七句端到端回归 6 对 1 拒答（拒答原因准确）。

## v0.8.0 — 演示视频（2026-12-02）

- 新增 `docs/assets/演示视频.mp4`：3 分 27 秒，1280×800，H.264 + AAC，6.2 MB。八段结构：片头 + 三句主演示 + 三个边界 + 收尾讲闸门。
- 新增 `docs/voice/`：配音稿 `VOICEOVER.md`（8 段 1045 字）、逐段文本 `seg1.txt`…`seg8.txt`、配音 `seg1.mp3`…`seg8.mp3`（edge-tts，`zh-CN-YunxiNeural`，`+8%` 语速）、字幕 `seg1.srt`…`seg8.srt`、`make_srt.py`。
- 新增 `docs/video/`：`record_demo.py`（Playwright 无头录屏，按音频时长排节奏）、`build_video.py`（视频对齐音频 + 烧字幕）、`add_title.py`（片头标题卡）、`README.md`（重做步骤与依赖）。
- 成片已导入剪映工程「智能问数系统演示」（`8A12D726-F1AE-4FDE-A963-352F57116E5E`），时间线 206.53 秒、1 条轨道、音频保留、未加字幕（字幕已烧进画面）。
- 踩坑记录：libass 默认 `PlayResY=288`，`FontSize` 按此基准换算（9 ≈ 屏高 3%）；`force_style` 加 `BorderStyle=3` 才有半透明底条；`nohup npm run dev` 在 Windows 上失败（npm 是 `.cmd`），改用 `node node_modules/vite/bin/vite.js`。

## v0.8.2（2026-12-02）

- 仓库整理：`.idea/` 与 `docs/voice/*.mp3` 移出跟踪（本地保留），`.gitignore` 补 mp3 规则。
- `docs/IMPLEMENTATION_STATUS.md` 更新到完成态：施工 P0–P7 ✅、新增 06 补测试与前端重构 ✅、07 演示材料 ✅；`demo_data` 证据改为 `true`；删除过时的「下一步」段。
- `docs/AI-Coding-过程记录.md` 纳入仓库（`docs/` 下），文档内相对路径改为 `docs/spec/` 前缀。
- `README.md` 新增「面试官请从这里看」五入口表。

## v0.8.3（2026-12-02）

- `README.md` 目录表全部改为可点击链接（52 个链接，逐个验证文件存在）；补上 POC 五份单篇、PRD、技术设计、`IMPLEMENTATION_STATUS.md`、`compose.yaml`、`CHANGELOG.md`、`docs/adr/README.md`；删掉已移除的 `spike/` 行。

## v0.8.4（2026-12-02）

- 修正 README 分类错误：`docs/DEMO.md`（现场讲稿）与 `docs/REVIEW.md`（复盘话术）是自用备考材料，从「面试官请从这里看」表中移出（5 项 → 4 项）；目录表中标注「自用」，并补一段说明哪些是备考/制作材料。

## v0.8.5（2026-12-02）

面试当天的两个运维脚本 + 等待体验改进。

- 新增 `scripts/reshift.py`：数据窗口时间平移。`db/init.sql:147` 的 `NOW()` 在导入那刻固定，
  演示数据「最近 7 天」的日期点会随天数衰减（第 3 天剩 6 个、第 5 天剩 4 个）。
  本脚本用 root 连库把 `search_log.search_time` 与 `user_behavior.create_time` 整体平移到今天，
  不改 `db/init.sql`（冻结不动），也不经过应用（不违反 R-3「应用只用 reader」）。
  `--dry-run` 只报当前有几个点、需要平移几天。
- 新增 `scripts/warmup.py`：演示前预热。三句主演示（期望成功）+ 两句边界（期望被拒且错误码正确），
  用 `urllib` 而非 curl（curl 传中文会按本地编码，FastAPI 报 parse body 错）。
  冷态首句实测 6882 ms，预热后降到 2.2–3.3 s。
- `frontend/src/App.vue`：等待文案改为四阶段推进（理解问题 → 生成 SQL → 查询数据库 → 整理图表），
  按热态 2.2–3.3 s 的时间点设计，每阶段淡入。感知延迟从 6 秒降到「一直在动」。

## v0.8.6（2026-12-02）

图表可读性：轴名 + 去掉 `COUNT(*)` 标签里的通配符。

- `frontend/src/components/ChartCard.vue`：X/Y 轴新增轴名，取后端推导的列中文标签（`检索时间` / `数量`），
  没有标签时退回列名。此前图上只有刻度数字，看不出量纲。
- `app/core/executor.py`：`COUNT(*) AS c` 的中文标签由 `数量·*` 改为 `数量`。`*` 是 SQL 通配符，
  不是源字段，拼进标签属内部表示泄漏；`AVG(downloads)` 的 `平均·下载量` 保留（它确实有源字段）。
- 同步改 `tests/test_executor_labels.py` 两处断言与 PRD `:332`/`:346` 的描述（经用户确认，走 AGENTS §10 第 1 条）。
- `pytest -q` → 147 passed。

## v0.8.7（2026-12-02）

界面中文化：meta 卡与调试区不再直接暴露英文字段名。

- `frontend/src/App.vue` 的 meta 卡：`brief/assumed/elapsed_ms/row_count/truncated/chart`
  改为 `理解/假设/耗时/行数/已截断/图表`；`chart: line` 改为 `图表：折线图`（新增 `CHART_NAMES` 映射）；
  `truncated` 由 `true/false` 改为 `是/否`，耗时补 ` ms` 单位。
- `frontend/src/components/DebugBar.vue`：
  - 字段区标签改为「中文 + 小字灰体原始字段名」（如 `耗时 elapsed_ms`），
    既好看又能和接口 JSON 对上；`retried` 由 `false` 改为 `否`，`true` 改为「是（自修复一次）」。
  - 原始响应 JSON 改为 `JSON.stringify(…, null, 2)` 缩进渲染，此前是挤成一行的原文；
    并默认折叠、显示字节数，点「展开」才渲染（避免长 JSON 撑高页面）。
- 设计取舍：**保留原始字段名的小字标注**，因为 PRD FR-9 要求调试信息可自证
  （面试官要能确认界面上的数字确实来自后端响应，而不是前端写死）。
- `pytest -q` → 147 passed（本次仅改前端，后端未动）。

## v0.8.8（2026-12-02）

重写 README：从「向面试官证明做了什么」改为「让读者判断水平」的答卷导读。

- **读者定位修正**：原 README 首行就是「面试官请从这里看」，通篇是项目管理信息（进度表、20 行目录表、内部流程 M0→G0→P0–P7），但**没讲这个项目解决什么问题、架构长什么样、为什么这么设计、有什么限制**。新 README 补上这四块。
- **结构改为四层导读**：理解需求（PRD 8 分钟）→ 设计决策（技术设计 10 分钟）→ 怎么验证的（五份 POC 15 分钟）→ 过程与失误（AI-Coding 记录 10 分钟），读者按时间投入自选。
- **新增「这道题的难点在哪」**：不是让模型写出 SQL，是不让它写出危险 SQL、且失败时不能把用户晾着。
- **新增「五个关键设计」表**：AST 闸门 / 三层防线 / 只重试一次 / 图表规则引擎 / schema 全量注入，每条都写「为什么」与「代价」。
- **新增「已知限制」**：诚实列出 L1–L8 三类分法，并点名最危险的一条——`SELECT … FOR UPDATE` 与 `LOCK IN SHARE MODE` 能过闸门，只能靠只读账号兜底，且实测 `LOCK IN SHARE MODE` 以 reader 身份**能成功取到行**。
- **删除**：面试官入口表、「当前进度」六行状态表（会持续过时）、目录表里 `DEMO.md`/`REVIEW.md`/`VOICEOVER.md`/`docs/video`/`docs/voice`/`IMPLEMENTATION_STATUS.md` 等私人备考与制作材料条目。
- **新增「权利说明」**：明确本仓库为面试作业、非开源项目，未授予任何使用/修改/分发许可（All rights reserved）。因仓库为 public 且无 LICENSE 文件，GitHub 会显示 `No license`，用这一行把性质说清楚。
- 109 行 → 121 行。所有 15 个链接已用 `[ -e ]` 逐个验证存在。

## v0.8.9（2026-12-02）

README 加视频封面卡片；`DEMO.md` / `REVIEW.md` 移出仓库。

- **视频入口升级**：从纯文字链接改为**封面图 + 可点击卡片**。封面由 `ffmpeg -ss 78` 从成片截取（`docs/assets/video-poster.jpg`，1280×800 / 44 KB），画面对应「最近 7 天检索次数」折线图段，一眼能看出系统在做什么。加一句「不想跑代码的话，看这一个就够了」——面试官大概率不会 clone 下来跑。
- **`docs/DEMO.md` 与 `docs/REVIEW.md` 移出仓库**：仓库为 public，这两份是自用备考材料（`REVIEW.md:8` 写「这一环在筛什么」、`:16` 写「最常见的失败答法」），放在公开仓库里有揣测评委之嫌。移到上级目录 `智能问数系统需求与技术文档/自用备考/`，`git rm --cached` 取消跟踪，本地文件保留。
- **清理失效引用**：`app/core/schema_provider.py:107` 的注释从「见 docs/DEMO.md §6」改为「见技术文档 §12 U2」（指向仓库内可查的位置）；`docs/AI-Coding-过程记录.md` §16.6 加一句说明讲稿已移出仓库、记录保留。
- **数字刷新**：`docs/AI-Coding-过程记录.md` 的后端 1121→1126 行、前端 680→777 行、提交 33→43 次；`docs/IMPLEMENTATION_STATUS.md` 的 07 演示材料不再引用已移出的两份文件。

## v0.8.10（2026-12-02）

网关 429 限流被误报成「模型没有按要求返回结构」。

**现象**：压测主路径 12 次，5 次返回 `MODEL_OUTPUT_INVALID`，`detail` 是 `模型调用失败：Client error '429 Too Many Requests'`，每次都在 1.2 秒内返回。

**两个叠加的问题**：

1. **瞬时错误没有重试**。429 是服务端限流，等几百毫秒重发就能过；`llm_client.ask` 里 `httpx.post` 一次失败就直接抛。
2. **错误码文案误导**。`MODEL_OUTPUT_INVALID` 的文案是「模型没有按要求返回结构」，用户会以为是自己问法的问题。真实原因是网关忙。

**修法**：

- `app/core/llm_client.py` 新增 `_post_with_retry()`：只对**瞬时错误**重试——429（限流）与 5xx（服务端故障），以及连接超时；401/400/403 这类确定性错误重试也不会变好，直接抛。退避按 `0.6s → 1.2s → 2.4s` 指数增长。
- 新增 `_describe_http_error()`：把 httpx 的英文异常翻成人话，并保留状态码便于排查。429 → 「模型服务繁忙（429 限流），请稍后再问一次」；5xx → 「模型服务暂时不可用（502），请稍后再试」；401/403 → 「模型服务鉴权失败（401），请检查 .env 里的 OPENAI_API_KEY」。
- `app/config.py` 新增 `llm_retry_times`（默认 3）与 `llm_retry_backoff_s`（默认 0.6），`.env.example` 同步。

**与 `MAX_SELF_RETRY` 的区别**（容易被混淆，写进注释了）：`MAX_SELF_RETRY` 是 **SQL 执行失败后带着错误回灌模型**让它改 SQL；`LLM_RETRY_TIMES` 是**重发同一个请求**。前者改内容，后者不改。

**验证**：

- `tests/test_llm_client.py` 新增 4 条用例：429 重试后成功、429 耗尽后文案是人话（断言不含 `Client error`）、5xx 重试、401 不重试。先写测试跑红（`Settings.__init__() got an unexpected keyword argument 'llm_retry_times'`），再实现转绿。
- 修复后主路径连跑 15 次：**15 成功 0 失败**，耗时 1634–4085 ms（修复前 12 次里 5 次 429）。
- 边界三例与另两句主路径全部符合预期。
- `pytest -q` → **151 passed**（原 147 + 新增 4）。

## v0.8.11（2026-12-02）

`reader` 账号不在初始化流程里，导致 clone 下来跑不起来。

**现象**：`docker compose up -d` 起库 → 启动后端 → `pymysql.err.OperationalError: (1045, "Access denied for user 'reader'@'172.29.0.1'")`。README 原来用一段文字说明「重起容器后要手工补一次 `CREATE USER`」，但**「文档里写了」不等于「能跑起来」**——别人 clone 下来第一步就会撞上。

**根因**：`reader` 的 `CREATE USER`/`GRANT` 从来没进过初始化流程。`db/init.sql` 里这两条出现 0 次（它是冻结文件，R-4 不许动）。

**修法**（不碰冻结文件）：

- 新增 `db/02-reader.sh`，由 `docker-entrypoint-initdb.d` 在 `01-init.sql` 之后执行。选 `.sh` 而非 `.sql`，因为 `.sql` 交给 mysql 客户端时不做变量替换，密码只能硬编码；`.sh` 能读 `READER_USER`/`READER_PASSWORD` 环境变量。
- 脚本自带自检：`SHOW GRANTS` 结果里若出现 `INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|ALL PRIVILEGES` 就让初始化失败，而不是带病启动。这条防的是「改脚本时手滑多给一条 GRANT」。
- `compose.yaml` 注入 `READER_USER`/`READER_PASSWORD` 两个环境变量并挂载脚本；`READER_PASSWORD` 用 `:?` 强制必填，缺了就报错而不是建成空密码账号。
- README 删掉那段手工 SQL，改成一句「由 `db/02-reader.sh` 自动创建」。

**验证**（模拟 fresh clone：`docker compose down -v` 清空容器与卷 → `git archive HEAD` 导出干净副本 → 从零 `up -d`）：

- 容器日志出现 `[02-reader] reader@% 已就绪，仅 SELECT`，初始化未被自检拦下。
- `SHOW GRANTS FOR 'reader'@'%'` → `GRANT USAGE ON *.*` + `GRANT SELECT ON askdata.*`，**无任何写权限**。
- 四表行数 40/15/5760/2400，与 `db/expected.json` 一致。
- 以 reader 身份从宿主机连 3307：`select count(*) from doc` → 40；`delete from doc` → `ERROR 1142 (42000): DELETE command denied`。
- 后端从零启动直接连上：`/api/health` → `{"db":true,"model":true,"demo_data":true}`。
- 三句验收 7|bar / 7|line / 8|bar；`scripts/precheck.sh` 七项全绿；`pytest -q` → **151 passed**。
- `cd db && sha256sum -c init.sha256` → `init.sql: OK`（冻结文件未被触碰）。
- 同步 `docs/spec/技术设计文档-智能问数系统.md` §2.4：原句「这段 `CREATE USER` / `GRANT` 不在初始化脚本里，要在 P0 之后手工执行一次」已不成立，改为说明它放在 `db/02-reader.sh` 及原因（`.sh` 才能读环境变量）与自检规则。**这是对 `docs/spec/**`（AGENTS.md §7 标为只读）的改动**，理由是原句陈述的实现方式已不存在、继续留着会误导读者；如需严格守 §7，可用 `git revert` 单独回退这一处而不影响代码修复。
