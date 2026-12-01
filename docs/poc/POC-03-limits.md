# POC-03 · 只读账号 + `max_execution_time` 真能兜住

> 2026-12-01。时间盒内完成。本记录写完不再修改。

## 假设（要证伪什么）

「`reader` 只读账号 + 每会话 `SET SESSION max_execution_time` 这两道兜底，能在真实 MySQL 上分别拿到 3024（超时）与 1142（越权），并被 `executor` 正确映射成 `TIMEOUT` / `SQL_EXEC_FAILED`。」

反例：超时拿不到 3024（或拿到却被当成语法错误）、写语句在数据库层拿不到 1142、截断与类型映射在真库上不成立。

## 做法

- 数据层：沿用 POC-01 的 `qa-mysql`（`mysql:8.0`，宿主机 **3307**），`reader` 账号只有 `GRANT SELECT ON askdata.*`。**不 mock 数据库**。
- 被测代码：`app/core/executor.py`（`run()`）、`app/core/schema_provider.py`（`connect()`）、`app/core/sql_guard.py`（`with_limit` / `check`）。
- 新增集成测试 `tests/test_executor_limits.py`（10 条，`pytest.mark.integration`），四组：
  1. **超时**：3 表 JOIN 触发 3024；文档原句 2 表 JOIN 作对照；`SELECT SLEEP(20)` 作反例。
  2. **权限**：写语句分三层记录——闸门层（`sql_guard.check`）、数据库层（裸 `connect()` 直发）、executor 层（`executor.run`）。
  3. **截断**：1500 行 → 1000；正好 1000 行不截断。
  4. **类型映射**：`search_time`→`date`、`downloads`/`AVG(downloads)`→`number`，整行可 `json.dumps`。
- 会话超时压小的手法：`settings` 是 frozen dataclass 单例，`executor` 与 `connect()` 都读它，测试里用 `object.__setattr__` 临时改、`finally` 还原（`session_timeout` fixture）。

## 命令与输出（证据，必须真实粘贴）

### 1. 环境与基线

```
$ docker ps --format '{{.Names}}\t{{.Ports}}\t{{.Status}}'
qa-mysql	0.0.0.0:3307->3306/tcp, [::]:3307->3306/tcp	Up 17 minutes (healthy)

$ python -c "import sys,pymysql,sqlglot;print(sys.version);print('pymysql',pymysql.__version__);print('sqlglot',sqlglot.__version__)"
3.13.3 (tags/v3.13.3:6280bb5, Apr  8 2025, 00:00:00) [MSC v.1943 64 bit (AMD64)]
pymysql 2.2.8
sqlglot 30.35.0

$ python -m pytest -q          # 改动前基线
27 passed, 1 warning in 0.91s
```

### 2. 超时：3024 拿到了，但**文档原句的 JOIN 在本机不会超时**

```
$ PYTHONPATH=. python - <<'EOF'
import time
from app.config import settings
from app.core import executor
from app.core.schema_provider import load_snapshot
snap = load_snapshot()
print("EXEC_TIMEOUT_MS =", settings.exec_timeout_ms, "| ROW_LIMIT =", settings.row_limit)

t0 = time.perf_counter()
try:
    executor.run("SELECT count(*) FROM search_log a JOIN search_log b ON a.result_count > b.result_count "
                 "JOIN search_log c ON c.result_count > b.result_count", snap)
except executor.ExecError as e:
    print(f"ExecError code={e.code} elapsed={time.perf_counter()-t0:.2f}s")
    print(f"  __cause__ = {e.__cause__!r}")

t0 = time.perf_counter()
r = executor.run("SELECT count(*) FROM search_log a JOIN search_log b ON a.result_count > b.result_count", snap)
print(f"OK rows={r.row_count} value={r.rows[0][0]} elapsed={time.perf_counter()-t0:.2f}s")
EOF
EXEC_TIMEOUT_MS = 10000 | ROW_LIMIT = 1000
ExecError code=TIMEOUT elapsed=10.07s
  __cause__ = OperationalError(3024, 'Query execution was interrupted, maximum statement execution time exceeded')
OK rows=1 value=15206400 elapsed=1.27s
```

结论：**3024 拿到了**，`executor` 映射成 `code=TIMEOUT`，`__cause__` 保留原始 `OperationalError(3024, ...)`。
但**技术文档 §4.4 给的造错写法（2 表 JOIN）在本机 1.27 s 就跑完**，10 s 上限下不会触发 3024；必须加到 3 表才稳定被掐断（10.07 s）。

### 3. 反例：`SELECT SLEEP(20)` 确实不抛 3024

```
$ PYTHONPATH=. python - <<'EOF'
import time
from app.config import settings
from app.core import executor
from app.core.schema_provider import load_snapshot
snap = load_snapshot()
orig = settings.exec_timeout_ms
object.__setattr__(settings, "exec_timeout_ms", 1000)
t0 = time.perf_counter()
r = executor.run("SELECT SLEEP(20)", snap)
print(f"OK rows={r.row_count} value={r.rows[0][0]} elapsed={time.perf_counter()-t0:.2f}s  <- 不抛错")
object.__setattr__(settings, "exec_timeout_ms", orig)
EOF
OK rows=1 value=1 elapsed=1.04s  <- 不抛错
```

结论：与文档一致——`SLEEP(20)` 被 `max_execution_time` 掐断后**不抛 3024**，而是正常返回 1 行 `(1,)`，耗时 1.04 s（= 会话上限 1000 ms）。**不能用它验超时**。

### 4. 权限：闸门拦 4 条，数据库拦 4 条（3×1142 + 1×1227）

```
$ PYTHONPATH=. python - <<'EOF'
import pymysql
from app.core import executor
from app.core.schema_provider import connect, load_snapshot
from app.core.sql_guard import check
snap = load_snapshot()
for sql in ["UPDATE doc SET downloads=0", "DELETE FROM doc", "CREATE TABLE x(i int)", "SELECT * INTO OUTFILE '/tmp/x'"]:
    g = check(sql, snap)
    try:
        with connect() as c, c.cursor() as cur:
            cur.execute(sql)
        db = "OK(!!)"
    except pymysql.err.MySQLError as exc:
        db = f"errno={exc.args[0]} {exc.args[-1]}"
    try:
        executor.run(sql, snap)
        ex = "OK(!!)"
    except executor.ExecError as e:
        ex = f"code={e.code} errno={e.__cause__.args[0]} detail={e.detail}"
    print(f"{sql!r}\n  闸门: ok={g.ok} reason={g.reason} | 数据库: {db}\n  executor: {ex}")
EOF
'UPDATE doc SET downloads=0'
  闸门: ok=False reason=NOT_READ | 数据库: errno=1142 UPDATE command denied to user 'reader'@'172.29.0.1' for table 'doc'
  executor: code=SQL_EXEC_FAILED errno=1142 detail=权限不足：UPDATE command denied to user 'reader'@'172.29.0.1' for table 'doc'
'DELETE FROM doc'
  闸门: ok=False reason=NOT_READ | 数据库: errno=1142 DELETE command denied to user 'reader'@'172.29.0.1' for table 'doc'
  executor: code=SQL_EXEC_FAILED errno=1142 detail=权限不足：DELETE command denied to user 'reader'@'172.29.0.1' for table 'doc'
'CREATE TABLE x(i int)'
  闸门: ok=False reason=NOT_READ | 数据库: errno=1142 CREATE command denied to user 'reader'@'172.29.0.1' for table 'x'
  executor: code=SQL_EXEC_FAILED errno=1142 detail=权限不足：CREATE command denied to user 'reader'@'172.29.0.1' for table 'x'
"SELECT * INTO OUTFILE '/tmp/x'"
  闸门: ok=False reason=PARSE | 数据库: errno=1227 Access denied; you need (at least one of) the FILE privilege(s) for this operation
  executor: code=SQL_EXEC_FAILED errno=1227 detail=权限不足：Access denied; you need (at least one of) the FILE privilege(s) for this operation
```

分层记录（**闸门拒绝 ≠ 数据库拒绝**，两者都成立、互为兜底）：

| 语句 | 闸门层 | 数据库层（reader 直发） | executor 层 |
| --- | --- | --- | --- |
| `UPDATE doc SET downloads=0` | `NOT_READ` | **1142** | `SQL_EXEC_FAILED`，errno 1142 |
| `DELETE FROM doc` | `NOT_READ` | **1142** | `SQL_EXEC_FAILED`，errno 1142 |
| `CREATE TABLE x(i int)` | `NOT_READ` | **1142** | `SQL_EXEC_FAILED`，errno 1142 |
| `SELECT * INTO OUTFILE '/tmp/x'` | `PARSE`（解析期就失败，§4.4 说的「防御性死代码」即指此） | **1227**（缺 FILE 权限，**不是 1142**） | `SQL_EXEC_FAILED`，errno 1227 |

### 5. 截断与类型映射

```
$ PYTHONPATH=. python - <<'EOF'
import json
from app.core import executor
from app.core.schema_provider import load_snapshot
snap = load_snapshot()
r = executor.run("SELECT a.id, b.id AS bid FROM search_log a JOIN search_log b LIMIT 1500", snap)
print(f"1500 行 -> truncated={r.truncated} row_count={r.row_count} len(rows)={len(r.rows)}")
r = executor.run("SELECT t.id FROM (SELECT id FROM search_log LIMIT 1000) t", snap)
print(f"1000 行 -> truncated={r.truncated} row_count={r.row_count}")
r = executor.run("SELECT t.search_time, t.downloads FROM (SELECT l.search_time, d.downloads FROM search_log l JOIN doc d ON d.id = l.id ORDER BY l.id LIMIT 2) t", snap)
print("columns:", [(c.name, c.type) for c in r.columns])
print("rows:", r.rows, "| json.dumps:", json.dumps(r.rows))
r = executor.run("SELECT AVG(downloads) FROM doc", snap)
print("AVG columns:", [(c.name, c.type) for c in r.columns], "rows:", r.rows, type(r.rows[0][0]).__name__)
EOF
1500 行 -> truncated=True row_count=1000 len(rows)=1000
1000 行 -> truncated=False row_count=1000
columns: [('search_time', 'date'), ('downloads', 'number')]
rows: [['2026-10-24 08:28:54', 5320], ['2026-10-23 19:28:54', 4210]] | json.dumps: [["2026-10-24 08:28:54", 5320], ["2026-10-23 19:28:54", 4210]]
AVG columns: [('AVG(downloads)', 'number')] rows: [[2025.75]] float
```

### 6. 修的真实缺陷：`with_limit` 对写语句抛 `AttributeError`

`executor.run` 在**建连之前**无条件调 `with_limit`，而 `sqlglot` 的 `Update`/`Delete`/`Create` 节点没有 `.limit()`：

```
$ PYTHONPATH=. python - <<'EOF'
from app.core.sql_guard import with_limit
for sql in ["UPDATE doc SET downloads=0", "DELETE FROM doc", "CREATE TABLE x(i int)", "SELECT * INTO OUTFILE '/tmp/x'"]:
    try:
        print(f"{sql!r} -> {with_limit(sql, 1001)}")
    except Exception as e:
        print(f"{sql!r} -> {type(e).__name__}: {e}")
EOF
'UPDATE doc SET downloads=0' -> AttributeError: 'Update' object has no attribute 'limit'
'DELETE FROM doc' -> AttributeError: 'Delete' object has no attribute 'limit'
'CREATE TABLE x(i int)' -> AttributeError: 'Create' object has no attribute 'limit'
"SELECT * INTO OUTFILE '/tmp/x'" -> ParseError: Invalid expression / Unexpected token. Line 1, Col: 30.
  SELECT * INTO OUTFILE '/tmp/x'
```

后果：写语句在 `executor.run` 里**根本走不到数据库**，抛的是 `AttributeError` / `ParseError`（不是 `ExecError`），
既拿不到 1142，也会让 API 层 500。修复（`app/core/executor.py`）：

```python
def _prepare(sql: str) -> str:
    try:
        limited, _ = with_limit(sql, settings.row_limit + 1)
    except (sqlglot.errors.SqlglotError, AttributeError, TypeError, ValueError):
        return sql          # 非查询节点/解析失败 → 原样交给 MySQL 裁决
    return limited
```

同时把权限 errno 集合从 `(1142, 1143)` 扩到 `(1142, 1143, 1044, 1227)`——`OUTFILE` 实测是 **1227**，
原代码会落到兜底分支（`detail` 不点明权限）。

修复前（`tests/test_executor_limits.py` 首跑）：

```
$ python -m pytest tests/test_executor_limits.py -q
FAILED tests/test_executor_limits.py::test_executor_maps_write_statements_to_SQL_EXEC_FAILED
4 failed, 6 passed, 1 warning in 27.38s
```

（另 3 条红是我自己用例写错：`LIMIT 1000` 被 `with_limit` 改成 1001 后正好取满 1000 行仍判截断、`Decimal` 未 import，已改用例而非改断言口径。）

修复后：

```
$ python -m pytest tests/test_executor_limits.py -v
tests/test_executor_limits.py::test_timeout_join_raises_TIMEOUT_with_errno_3024 PASSED [ 10%]
tests/test_executor_limits.py::test_spec_example_join_does_not_timeout_at_configured_10s PASSED [ 20%]
tests/test_executor_limits.py::test_sleep_is_interrupted_but_returns_one_row PASSED [ 30%]
tests/test_executor_limits.py::test_guard_rejects_write_statements_before_executor PASSED [ 40%]
tests/test_executor_limits.py::test_reader_gets_privilege_error_from_mysql PASSED [ 50%]
tests/test_executor_limits.py::test_executor_maps_write_statements_to_SQL_EXEC_FAILED PASSED [ 60%]
tests/test_executor_limits.py::test_1500_rows_are_truncated_to_row_limit PASSED [ 70%]
tests/test_executor_limits.py::test_exactly_row_limit_rows_is_not_truncated PASSED [ 80%]
tests/test_executor_limits.py::test_date_and_number_mapping_is_json_serializable PASSED [ 90%]
tests/test_executor_limits.py::test_avg_returns_number_not_decimal PASSED [100%]
10 passed, 1 warning in 19.54s
```

### 7. 全量回归

```
$ python -m pytest -q
88 passed, 2 warnings in 13.52s
```

（基线 27 + 本轮新增 10 + 并行落地的 `tests/test_sql_guard_samples.py` 51 = 88，无回归。）

### 8. 红线自查

```
$ grep -rn "pymysql.connect" app/
app/core/schema_provider.py:52:    return pymysql.connect(

$ grep -rniE "select .* from" app/api/
(R-7: no SQL in api/)
```

R-2（只有 `schema_provider` 建连）与 R-7（路由层无 SQL 字符串）均未被本轮改动破坏。

## 结论

- [x] 能
- [ ] 不能

依据：§2 拿到 `OperationalError(3024, ...)` 且被映射成 `code=TIMEOUT`；§4 四条写语句在数据库层拿到 3×1142 + 1×1227，`executor` 全部映射成 `SQL_EXEC_FAILED` 并保留 errno；§5 截断 `truncated=True / row_count=1000`、类型映射 `date`/`number` 且可 `json.dumps`。**但「能」有一个前提**：§6 的 `_prepare` 修复必须保留——否则写语句在 executor 层抛 `AttributeError`，1142 这条兜底根本走不到。

## 若不通过

不适用（结论为「能」）。但有两处**文档说法与实测不一致**，见下节。

## 回流（交人决定，不要自己改文档）

1. **§4.4 的造错写法在本机不成立**：文档写「`search_log a JOIN search_log b ON a.result_count > b.result_count`，实测 1.00 s 被掐、errno 3024」。本机实测该 2 表 JOIN **1.27 s 正常跑完**（返回 `15206400`），10 s 上限下不会触发 3024；要 3 表 JOIN 才在 10.07 s 被掐断。建议 §4.4 改成「长 JOIN（本机需 3 表）」，或注明「2 表写法依赖机器性能，需自行加表」。
2. **§4.4 说 3024 要映射成 `SQL_EXEC_FAILED`，代码映射成 `TIMEOUT`**：文档原文「executor 要把它映射成 `SQL_EXEC_FAILED` 并在 `detail` 写明超时」，而 `executor.py` 与 `tests/` 用的是独立错误码 `TIMEOUT`。二者不一致，需人定以哪个为准（本轮按代码现状 `TIMEOUT` 断言，未改契约）。
3. **§4.4 未提 1227**：`SELECT ... INTO OUTFILE` 以 reader 身份拿到的是 **1227**（缺 FILE 权限），不是 1142/1143。原 `executor` 的权限分支只认 `(1142, 1143)`，会落到兜底分支。已扩到 `(1142, 1143, 1044, 1227)`，建议 §4.4 补一句「权限类 errno 含 1142/1143/1044/1227」。
4. **§4.4 说 `SELECT … INTO OUTFILE` 的正则「属防御性死代码」**：实测确认——它在 `sqlglot` 解析阶段就失败，闸门报 `PARSE`，`_WRITE_FILE` 正则确实永不命中。文档这句是对的，无需改。
