"""POC-03：只读账号 + max_execution_time 能不能兜住（集成测试，真连 3307）。

四件事：
1. 超时：长 JOIN 被 max_execution_time 掐断 → pymysql errno 3024 → ExecError(code="TIMEOUT")。
   同时复现技术文档 §4.4 的两个写法：文档原句的 JOIN 在 EXEC_TIMEOUT_MS=10000 下**不会**被掐；
   `SELECT SLEEP(20)` 被掐断但**不抛错**、返回 1 行。
2. 权限：写语句分别记录「闸门拒绝」与「数据库拒绝」两层结果；executor 侧统一映射成
   SQL_EXEC_FAILED，且底层 errno 必须与数据库直接执行时一致（1142 / 1227）。
3. 截断：1001 行 → truncated=True、row_count=1000；正好 1000 行不截断。
4. 类型映射：search_time→date、downloads/AVG(downloads)→number，且整行可 json.dumps。

前置：`docker compose up -d`（qa-mysql 映射到宿主机 3307）+ 仓库根 `.env`。不 mock 数据库。
"""

from __future__ import annotations

import decimal
import json
import time

import pymysql
import pytest

from app.config import settings
from app.core import executor
from app.core.schema_provider import connect, load_snapshot
from app.core.sql_guard import Reason, check

pytestmark = pytest.mark.integration

# 权限类错误：1142 命令/表越权、1143 列越权、1044 库越权、1227 缺特定权限（如 FILE）
PRIV_ERRNOS = (1142, 1143, 1044, 1227)

WRITE_STATEMENTS = [
    "UPDATE doc SET downloads=0",
    "DELETE FROM doc",
    "CREATE TABLE x(i int)",
    "SELECT * INTO OUTFILE '/tmp/x'",
]

# 技术文档 §4.4 原文的造错写法（2 表）；3 表版才是本机实测能在 10 s 内被掐断的写法。
SPEC_JOIN = "SELECT count(*) FROM search_log a JOIN search_log b ON a.result_count > b.result_count"
TIMEOUT_JOIN = (
    "SELECT count(*) FROM search_log a JOIN search_log b ON a.result_count > b.result_count "
    "JOIN search_log c ON c.result_count > b.result_count"
)


@pytest.fixture(scope="module")
def snapshot():
    return load_snapshot()


@pytest.fixture()
def session_timeout():
    """把会话超时临时压小，好在 1 s 量级复现中断（yield 的函数负责改，退出时还原）。

    `settings` 是 frozen dataclass 单例，executor.connect() 与 SET SESSION 都读它，
    所以只能就地改；直接 setattr 会被 frozen 拦住，用 object.__setattr__ 绕过。
    """
    original = settings.exec_timeout_ms

    def _set(ms: int) -> None:
        object.__setattr__(settings, "exec_timeout_ms", ms)

    try:
        yield _set
    finally:
        object.__setattr__(settings, "exec_timeout_ms", original)


# ---------------------------------------------------------------- 1. 超时


def test_timeout_join_raises_TIMEOUT_with_errno_3024(snapshot):
    """长 JOIN 超过 EXEC_TIMEOUT_MS → ExecError(code=TIMEOUT)，底层 errno==3024。"""
    started = time.perf_counter()
    with pytest.raises(executor.ExecError) as excinfo:
        executor.run(TIMEOUT_JOIN, snapshot)
    elapsed = time.perf_counter() - started

    err = excinfo.value
    assert err.code == "TIMEOUT", f"code 应为 TIMEOUT，实际 {err.code}（detail={err.detail}）"
    cause = err.__cause__
    assert isinstance(cause, pymysql.err.OperationalError), f"底层异常应为 OperationalError，实际 {type(cause)!r}"
    assert cause.args[0] == 3024, f"底层 errno 应为 3024，实际 {cause.args[0]!r}：{cause.args[-1] if cause.args else cause}"
    # 被掐断的时间必须落在配置的 10 s 附近，而不是跑完
    assert elapsed < settings.exec_timeout_ms / 1000 + 5


def test_spec_example_join_does_not_timeout_at_configured_10s(snapshot):
    """文档 §4.4 的 2 表 JOIN 在本机 1.2 s 就跑完，10 s 上限下**不会** 3024。

    这条用例是「文档说法 vs 实测」的守门人：一旦真被掐断就会红。
    """
    started = time.perf_counter()
    result = executor.run(SPEC_JOIN, snapshot)  # 不抛 ExecError
    elapsed = time.perf_counter() - started

    assert result.row_count == 1
    assert int(result.rows[0][0]) > 0
    assert elapsed < settings.exec_timeout_ms / 1000, (
        f"文档原句 JOIN 用时 {elapsed:.2f}s，超过了 {settings.exec_timeout_ms} ms 上限"
    )


def test_sleep_is_interrupted_but_returns_one_row(session_timeout, snapshot):
    """`SELECT SLEEP(20)`：被中断后**不抛 3024**，而是返回 1 行 (1,)。"""
    session_timeout(1000)
    started = time.perf_counter()
    result = executor.run("SELECT SLEEP(20)", snapshot)  # 关键：不抛错
    elapsed = time.perf_counter() - started

    assert result.truncated is False
    assert result.row_count == 1
    assert result.rows[0][0] == 1
    assert elapsed < 5, f"SLEEP 应在 {settings.exec_timeout_ms} ms 处被打断，实际用掉 {elapsed:.2f}s"



# ---------------------------------------------------------------- 2. 权限


def test_guard_rejects_write_statements_before_executor(snapshot):
    """第一层：写语句在闸门就被挡（生产路径根本走不到 executor）。"""
    reasons = {sql: check(sql, snapshot).reason for sql in WRITE_STATEMENTS}
    assert reasons["UPDATE doc SET downloads=0"] == Reason.NOT_READ
    assert reasons["DELETE FROM doc"] == Reason.NOT_READ
    assert reasons["CREATE TABLE x(i int)"] == Reason.NOT_READ
    # OUTFILE 在解析阶段就失败，闸门 1 报 PARSE（§4.4 原文的「防御性死代码」即指此）
    assert reasons["SELECT * INTO OUTFILE '/tmp/x'"] == Reason.PARSE


def test_reader_gets_privilege_error_from_mysql():
    """第二层：绕过闸门直连数据库，reader 账号被 MySQL 自己挡下。"""
    actual = {}
    for sql in WRITE_STATEMENTS:
        with pytest.raises(pymysql.err.MySQLError) as excinfo:
            with connect() as conn, conn.cursor() as cur:
                cur.execute(sql)
        errno = excinfo.value.args[0]
        assert errno in PRIV_ERRNOS, f"{sql!r} 拿到 errno={errno}，不在权限错误集合 {PRIV_ERRNOS}"
        actual[sql] = errno
    # 实测：3 条 1142（命令/表越权）+ 1 条 1227（缺 FILE 权限，OUTFILE 不是 1142）
    assert list(actual.values()) == [1142, 1142, 1142, 1227], actual


def test_executor_maps_write_statements_to_SQL_EXEC_FAILED():
    """第三层：executor.run 把数据库的权限错误映射成 SQL_EXEC_FAILED，且不吞 errno。"""
    expected = {
        "UPDATE doc SET downloads=0": 1142,
        "DELETE FROM doc": 1142,
        "CREATE TABLE x(i int)": 1142,
        "SELECT * INTO OUTFILE '/tmp/x'": 1227,
    }
    for sql, errno in expected.items():
        with pytest.raises(executor.ExecError) as excinfo:
            executor.run(sql)
        err = excinfo.value
        assert err.code == "SQL_EXEC_FAILED", f"{sql!r} 的 code 是 {err.code}，detail={err.detail}"
        assert "权限" in err.detail, f"{sql!r} 的 detail 未点明权限：{err.detail!r}"
        cause = err.__cause__
        assert isinstance(cause, pymysql.err.MySQLError), f"{sql!r} 的底层异常是 {type(cause)!r}"
        assert cause.args[0] == errno, f"{sql!r} 底层 errno 应为 {errno}，实际 {cause.args[0]!r}"


# ---------------------------------------------------------------- 3. 截断


def test_1500_rows_are_truncated_to_row_limit(snapshot):
    result = executor.run("SELECT a.id, b.id AS bid FROM search_log a JOIN search_log b LIMIT 1500", snapshot)
    assert result.truncated is True
    assert result.row_count == 1000
    assert len(result.rows) == 1000


def test_exactly_row_limit_rows_is_not_truncated(snapshot):
    # 内层先截到 1000 行，外层 with_limit 再放到 1001：正好 1000 行 → 不该判截断
    result = executor.run("SELECT t.id FROM (SELECT id FROM search_log LIMIT 1000) t", snapshot)
    assert result.truncated is False
    assert result.row_count == 1000


# ---------------------------------------------------------------- 4. 类型映射


def test_date_and_number_mapping_is_json_serializable(snapshot):
    result = executor.run(
        "SELECT l.search_time, d.downloads FROM search_log l JOIN doc d ON d.id = l.id ORDER BY l.id LIMIT 5",
        snapshot,
    )
    types = {c.name: c.type for c in result.columns}
    assert types == {"search_time": "date", "downloads": "number"}, types

    from datetime import date, datetime
    from decimal import Decimal

    for row in result.rows:
        assert isinstance(row[0], str) and not isinstance(row[0], (datetime, date))
        assert isinstance(row[1], int)
        assert not isinstance(row[1], (Decimal, bytes))
    assert json.dumps(result.rows)  # 不抛 TypeError 才算过


def test_avg_returns_number_not_decimal(snapshot):
    result = executor.run("SELECT AVG(downloads) FROM doc", snapshot)
    assert [c.type for c in result.columns] == ["number"]
    value = result.rows[0][0]
    assert isinstance(value, float) and not isinstance(value, decimal.Decimal)
    assert json.dumps(result.rows)
