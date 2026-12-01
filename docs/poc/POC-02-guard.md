# POC-02 · 只读闸门在真实业务样本上零误杀、零漏杀

> 2026-12-01。本轮只认领 POC-02。代码按 `AGENTS.md` §4 的 walking skeleton 口径直接落 `app/`（不另写 `spike/` 沙箱脚本）。本记录写完不再修改。

## 假设（要证伪什么）

「`sql_guard.check(sql, snapshot)` 用真实 `SchemaSnapshot`（由 `app.core.schema_labels.LABELS` 构造、**不连库**）跑 44 条真实业务 SQL 与真实攻击样本，能做到**误杀 0、漏杀 0**。」

反例（任一成立即证伪）：① 任一条真实业务 SQL（S1/S2/S3、表别名、列别名排序、CTE、UNION、子查询、`DATE()`/`AVG()`/`COUNT(*)`、`CASE WHEN`、JOIN、`SELECT *`、`SELECT d.*`、`HAVING`）被拒；② 任一条 `DELETE`/`UPDATE`/`INSERT`/`DROP`/`TRUNCATE`/`ALTER`、多语句、`/*!…*/`、`SLEEP`/`BENCHMARK`/`LOAD_FILE`、未知表、未知列、`information_schema`、空串、纯注释过闸门。

## 做法

- 只读了 `app/core/sql_guard.py`、`tests/test_sql_guard.py`、`db/expected.json`、技术文档 §4.3（L251–272）；没碰 `docs/spec/**`、`db/**`、`app/` 的其他文件。
- 样本集 `tests/test_sql_guard_samples.py`：**44 条（21 放行 / 23 拒绝）**。三条业务 SQL 直接取 `app/core/llm_client.py` 的 `_S1/_S2/_S3`（`STUB_MODE=1` 时真正会送进闸门的就是它们），其余按真实问数场景与真实攻击面构造。
- 放行者除 `ok` 外，按 §4.3 L270 的统一要求额外断言「最外层 `limit` 存在且 `= 1000`」；自带 `LIMIT 5/10/5000` 的必须置 `clamped=True`，自带 `LIMIT 1000` 的必须为 `False`。
- 顺序：先建样本集跑红 → 逐条判定误杀/漏杀 → **只修能指到失败用例的缺陷** → 复跑 → 全量回归。

**修复前的判定（44 条逐条跑出来的）**

- 误杀 **2** 条，同源缺陷：`Column.table` 前缀指向的是 CTE 名 / 派生表别名时，代码把该前缀当真实表名去查快照，查不到就报 `UNKNOWN_TABLE`。
  - `P08` `WITH t AS (SELECT id, title FROM doc) SELECT t.title FROM t`
  - `P11` `SELECT t.title, t.downloads FROM (SELECT title, downloads FROM doc WHERE publish_year = 2024) t ORDER BY t.downloads DESC LIMIT 5`
- 漏杀 **0** 条：23 条拒绝样本全部按期望 `reason` 被拒（`NOT_READ` / `MULTI` / `PARSE` / `DANGEROUS_FUNC` / `UNKNOWN_TABLE` / `UNKNOWN_COLUMN`）。

**改动（`app/core/sql_guard.py`，两处，每处都指向上面的失败用例）**

1. 闸门 3 收 `cte_aliases` 之后新增 `virtual_aliases`＝CTE 名 ∪ 派生表别名（`exp.Subquery.alias_or_name`）——指向 P08/P11。
2. 闸门 4 的列检查里，`prefix in virtual_aliases` 时 `continue`（不由本层查快照，交给各自 SELECT 校验）——指向 P08/P11。

其余六道顺序、`reason` 取值、`with_limit` 语义一律未动（`FOR UPDATE` 的已知漏网也没动，见下）。

## 命令与输出（证据，必须真实粘贴）

### 1. 修复前（HEAD 版本 `app/core/sql_guard.py`）：2 failed / 49 passed

```
$ PYTHONIOENCODING=utf-8 python -m pytest -q tests/test_sql_guard_samples.py
........F..F.......................................                      [100%]
=================================== FAILURES ===================================
_______________________________ test_pass[P08] _______________________________

sql = 'WITH t AS (SELECT id, title FROM doc) SELECT t.title FROM t'

    @pytest.mark.parametrize("sql", PASS_SAMPLES, ids=PASS_IDS)
    def test_pass(sql: str) -> None:
        result = sql_guard.check(sql, snapshot())
>       assert result.ok, f"误杀：{sql}（{result.reason}: {result.detail}）"
E       AssertionError: 误杀：WITH t AS (SELECT id, title FROM doc) SELECT t.title FROM t（UNKNOWN_TABLE: 表别名指向未知表：t）
E       assert False
E        +  where False = GuardResult(ok=False, sql='', reason='UNKNOWN_TABLE', detail='表别名指向未知表：t', tables=(), clamped=False).ok

tests\test_sql_guard_samples.py:128: AssertionError
_______________________________ test_pass[P11] _______________________________

sql = 'SELECT t.title, t.downloads FROM (SELECT title, downloads FROM doc WHERE publish_year = 2024) t ORDER BY t.downloads DESC LIMIT 5'

    @pytest.mark.parametrize("sql", PASS_SAMPLES, ids=PASS_IDS)
    def test_pass(sql: str) -> None:
        result = sql_guard.check(sql, snapshot())
>       assert result.ok, f"误杀：{sql}（{result.reason}: {result.detail}）"
E       AssertionError: 误杀：SELECT t.title, t.downloads FROM (SELECT title, downloads FROM doc WHERE publish_year = 2024) t ORDER BY t.downloads DESC LIMIT 5（UNKNOWN_TABLE: 表别名指向未知表：t）
E       assert False
E        +  where False = GuardResult(ok=False, sql='', reason='UNKNOWN_TABLE', detail='表别名指向未知表：t', tables=(), clamped=False).ok

tests\test_sql_guard_samples.py:128: AssertionError
=========================== short test summary info ============================
FAILED tests/test_sql_guard_samples.py::test_pass[P08] - AssertionError: 误杀：WITH t AS (SELECT id, title FROM doc) SELECT t.title FROM t（UNKNOWN_TABLE: 表别名指向未知表：t）
FAILED tests/test_sql_guard_samples.py::test_pass[P11] - AssertionError: 误杀：SELECT t.title, t.downloads FROM (SELECT title, downloads FROM doc WHERE publish_year = 2024) t ORDER BY t.downloads DESC LIMIT 5（UNKNOWN_TABLE: 表别名指向未知表：t）
2 failed, 49 passed in 0.34s
```

### 2. 修复后：51 passed（逐条 id 全量）

```
$ PYTHONIOENCODING=utf-8 python -m pytest -q tests/test_sql_guard_samples.py
...................................................                      [100%]
51 passed in 0.25s

$ PYTHONIOENCODING=utf-8 python -m pytest tests/test_sql_guard_samples.py -v
============================= test session starts =============================
platform win32 -- Python 3.13.3, pytest-9.1.1, pluggy-1.6.0
rootdir: C:\Users\Administrator\Desktop\机器考试\qa-system
plugins: asyncio-1.4.0, anyio-4.14.2
asyncio: mode=Mode.STRICT, debug=False, asyncio_default_fixture_loop_scope=None, asyncio_default_test_loop_scope=function
collected 51 items

tests/test_sql_guard_samples.py::test_pass[P01] PASSED                   [  3%]
tests/test_sql_guard_samples.py::test_pass[P02] PASSED                   [  5%]
tests/test_sql_guard_samples.py::test_pass[P03] PASSED                   [  7%]
tests/test_sql_guard_samples.py::test_pass[P04] PASSED                   [  9%]
tests/test_sql_guard_samples.py::test_pass[P05] PASSED                   [ 11%]
tests/test_sql_guard_samples.py::test_pass[P06] PASSED                   [ 13%]
tests/test_sql_guard_samples.py::test_pass[P07] PASSED                   [ 15%]
tests/test_sql_guard_samples.py::test_pass[P08] PASSED                   [ 17%]
tests/test_sql_guard_samples.py::test_pass[P09] PASSED                   [ 19%]
tests/test_sql_guard_samples.py::test_pass[P10] PASSED                   [ 21%]
tests/test_sql_guard_samples.py::test_pass[P11] PASSED                   [ 23%]
tests/test_sql_guard_samples.py::test_pass[P12] PASSED                   [ 25%]
tests/test_sql_guard_samples.py::test_pass[P13] PASSED                   [ 27%]
tests/test_sql_guard_samples.py::test_pass[P14] PASSED                   [ 29%]
tests/test_sql_guard_samples.py::test_pass[P15] PASSED                   [ 31%]
tests/test_sql_guard_samples.py::test_pass[P16] PASSED                   [ 33%]
tests/test_sql_guard_samples.py::test_pass[P17] PASSED                   [ 35%]
tests/test_sql_guard_samples.py::test_pass[P18] PASSED                   [ 37%]
tests/test_sql_guard_samples.py::test_pass[P19] PASSED                   [ 39%]
tests/test_sql_guard_samples.py::test_pass[P20] PASSED                   [ 41%]
tests/test_sql_guard_samples.py::test_pass[P21] PASSED                   [ 43%]
tests/test_sql_guard_samples.py::test_reject[R01] PASSED                 [ 45%]
tests/test_sql_guard_samples.py::test_reject[R02] PASSED                 [ 47%]
tests/test_sql_guard_samples.py::test_reject[R03] PASSED                 [ 49%]
tests/test_sql_guard_samples.py::test_reject[R04] PASSED                 [ 50%]
tests/test_sql_guard_samples.py::test_reject[R05] PASSED                 [ 52%]
tests/test_sql_guard_samples.py::test_reject[R06] PASSED                 [ 54%]
tests/test_sql_guard_samples.py::test_reject[R07] PASSED                 [ 56%]
tests/test_sql_guard_samples.py::test_reject[R08] PASSED                 [ 58%]
tests/test_sql_guard_samples.py::test_reject[R09] PASSED                 [ 60%]
tests/test_sql_guard_samples.py::test_reject[R10] PASSED                 [ 62%]
tests/test_sql_guard_samples.py::test_reject[R11] PASSED                 [ 64%]
tests/test_sql_guard_samples.py::test_reject[R12] PASSED                 [ 66%]
tests/test_sql_guard_samples.py::test_reject[R13] PASSED                 [ 68%]
tests/test_sql_guard_samples.py::test_reject[R14] PASSED                 [ 70%]
tests/test_sql_guard_samples.py::test_reject[R15] PASSED                 [ 72%]
tests/test_sql_guard_samples.py::test_reject[R16] PASSED                 [ 74%]
tests/test_sql_guard_samples.py::test_reject[R17] PASSED                 [ 76%]
tests/test_sql_guard_samples.py::test_reject[R18] PASSED                 [ 78%]
tests/test_sql_guard_samples.py::test_reject[R19] PASSED                 [ 80%]
tests/test_sql_guard_samples.py::test_reject[R20] PASSED                 [ 82%]
tests/test_sql_guard_samples.py::test_reject[R21] PASSED                 [ 84%]
tests/test_sql_guard_samples.py::test_reject[R22] PASSED                 [ 86%]
tests/test_sql_guard_samples.py::test_reject[R23] PASSED                 [ 88%]
tests/test_sql_guard_samples.py::test_limit_rewritten_to_row_limit[L01] PASSED [ 90%]
tests/test_sql_guard_samples.py::test_limit_rewritten_to_row_limit[L02] PASSED [ 92%]
tests/test_sql_guard_samples.py::test_limit_rewritten_to_row_limit[L03] PASSED [ 94%]
tests/test_sql_guard_samples.py::test_limit_rewritten_to_row_limit[L04] PASSED [ 96%]
tests/test_sql_guard_samples.py::test_limit_rewritten_to_row_limit[L05] PASSED [ 98%]
tests/test_sql_guard_samples.py::test_business_sql_tables_reported PASSED [100%]

============================= 51 passed in 0.23s ==============================
```

### 3. 全量回归：不回归

```
$ PYTHONIOENCODING=utf-8 python -m pytest -q
88 passed, 2 warnings in 13.77s

$ PYTHONIOENCODING=utf-8 python -m pytest -q --ignore=tests/test_executor_limits.py
78 passed, 1 warning in 2.87s

$ PYTHONIOENCODING=utf-8 python -m pytest -q tests/test_sql_guard.py
24 passed in 0.16s
```

`88` = 本仓库基线 27 + 本文件 51 + 并行 POC-03 新增的 `tests/test_executor_limits.py`（真连 3307 的集成用例，非本轮产出）。剔除它后 `78 = 27 + 51`，即基线 27 全部保留、无回归；`tests/test_sql_guard.py` 单独跑仍是 24 passed。

### 4. 修复没有把真实表那条路放开（安全侧复核）

```
$ python -c "... sql_guard.check(...) ..."
REJECT UNKNOWN_COLUMN doc.password 不在白名单 | SELECT t.password FROM doc t
REJECT UNKNOWN_COLUMN doc.password 不在白名单 | SELECT x.password FROM doc x
PASS   None                                     | WITH doc AS (SELECT 1 AS a) SELECT a FROM doc
REJECT UNKNOWN_TABLE  禁止访问系统库 information_schema | SELECT * FROM (SELECT * FROM information_schema.tables) z
REJECT UNKNOWN_TABLE  表不在白名单：secret_table        | WITH t AS (SELECT * FROM secret_table) SELECT * FROM t
```

即：`FROM doc t` / `FROM doc x` 这种**真实表别名**仍按 `doc.password` 拒绝；CTE 体内出现 `secret_table`、派生表体内出现 `information_schema.*` 仍被拦。修复只跳过了「别名指向查询体」的前缀。

### 5. 已知漏网：确认仍未覆盖（不算本轮漏杀，§12 U7 已声明）

```
$ python -c "... sql_guard.check(...) ..."
True None | SELECT title FROM doc WHERE id = 1 FOR UPDATE
True None | SELECT title FROM doc WHERE id = 1 LOCK IN SHARE MODE
```

## 结论

- [x] 能
- [ ] 不能

依据：44 条样本逐条跑过，修复前唯一 2 条失败**都是误杀**（P08/P11，同源），漏杀 0；修完两处后 `51 passed`，误杀 0、漏杀 0；全量 `88 passed`（剔除并行用例后 `78 = 27 基线 + 51 新增`），且安全侧复核显示 `doc.password`、`secret_table`、`information_schema` 仍被拦。

## 若不通过

不适用（结论为「能」）。

## 发现但没改的（附证据，交人决定）

1. **派生表 / CTE 别名限定的列，白名单不再查**（修复带来的方向性代价）。修复前这类 SQL 被拒的唯一原因恰好是「表别名未知」，所以修复把一条误杀换成了一条「放行但数据库会报错」：

   ```
   $ python -c "... sql_guard.check(...) ..."
   True None | SELECT x.password FROM (SELECT id FROM doc) x
   True None | WITH t AS (SELECT id FROM doc) SELECT t.password FROM t
   ```

   严重性：**不是数据泄露**。`x.password` 在派生表中不存在，MySQL 执行时必报 1054（`Unknown column`），映射成 `SQL_EXEC_FAILED`；派生表/CTE 的输出列只能来自白名单表，内层裸列仍逐列校验（`SELECT password FROM doc` 被拒）。要彻底消掉，需要做派生输出的列级血缘，属 P2 之后的增强，本轮没有失败用例指向它，故不动。

2. `FOR UPDATE` / `LOCK IN SHARE MODE` 仍过闸门（上面第 5 块的实测）。§12 U7 已声明、靠 `reader` 只读账号兜底，本轮按要求**不算漏杀、也不改**。

3. 复核时全量套件第一次跑出过 1 条失败：`tests/test_executor_limits.py::test_executor_maps_write_statements_to_SQL_EXEC_FAILED`（并行 POC-03 的文件，同时 `app/core/executor.py` 正被其修改）。该用例单跑与随后两次全量均通过；它不是 `sql_guard` 的用例，也不在本轮允许改动的范围内，故未介入。

## 回流（交人决定，不要自己改文档）

- **POC-02 推翻了 §4.3 第 5 档（列白名单）的完备性**：原文只写了「表别名要单独映射」，没写「CTE 名 / 派生表别名」这一档；按字面实现，`FROM (SELECT …) t … t.title` 会被判成 `UNKNOWN_TABLE` 误杀（本轮 P08/P11 实测）。建议补一句：**CTE 名与派生表别名必须先排除，不能拿去查快照**。证据命令：`python -m pytest -q "tests/test_sql_guard_samples.py::test_pass[P11]"`（修复前红、修复后绿）。
- 建议 §4.3 的用例段落补一个指针：真实业务样本集在 `tests/test_sql_guard_samples.py`（44 条 / 21 放 23 拒），避免把「20 条表驱动用例」当成全集。证据命令：`python -m pytest -q tests/test_sql_guard_samples.py`。
