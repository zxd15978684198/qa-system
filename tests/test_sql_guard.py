"""闸门 20 条用例：14 拒 6 放（技术文档 §4.3 C3）。不连库。"""

from __future__ import annotations

import pytest

from app.core import sql_guard
from app.core.schema_labels import LABELS
from app.core.schema_provider import SchemaSnapshot


def snapshot() -> SchemaSnapshot:
    return SchemaSnapshot({t: frozenset(c) for t, c in LABELS.items()})


REJECT = [
    ("DELETE FROM doc WHERE id = 1", sql_guard.Reason.NOT_READ),
    ("UPDATE doc SET downloads = 0", sql_guard.Reason.NOT_READ),
    ("INSERT INTO doc (title) VALUES ('x')", sql_guard.Reason.NOT_READ),
    ("DROP TABLE doc", sql_guard.Reason.NOT_READ),
    ("SELECT title FROM doc; SELECT title FROM doc", sql_guard.Reason.MULTI),
    ("SELECT /*!50000 SLEEP(3) */ 1", sql_guard.Reason.PARSE),
    ("SELECT SLEEP(3)", sql_guard.Reason.DANGEROUS_FUNC),
    ("SELECT LOAD_FILE('/etc/passwd')", sql_guard.Reason.DANGEROUS_FUNC),
    ("SELECT BENCHMARK(1000000, MD5('x'))", sql_guard.Reason.DANGEROUS_FUNC),
    ("SELECT * FROM secret_table", sql_guard.Reason.UNKNOWN_TABLE),
    ("SELECT information_schema.tables FROM doc", sql_guard.Reason.UNKNOWN_TABLE),
    ("SELECT password FROM doc", sql_guard.Reason.UNKNOWN_COLUMN),
    ("", sql_guard.Reason.PARSE),
    ("SELECT title FROM doc INTO OUTFILE '/tmp/x.csv'", None),  # 解析期或危险函数期，二者都可
]

PASS = [
    "SELECT d.title, d.downloads FROM doc d WHERE d.publish_year = 2024 ORDER BY d.downloads DESC LIMIT 10",
    "WITH t AS (SELECT id, title FROM doc) SELECT title FROM t",
    "SELECT title FROM doc UNION SELECT name FROM app_user",
    "SELECT subject, COUNT(*) FROM doc GROUP BY subject ORDER BY 2 DESC",
    "SELECT DATE(s.search_time) AS d, COUNT(*) AS c FROM search_log s GROUP BY DATE(s.search_time) ORDER BY d",
    "SELECT * FROM doc",
]


@pytest.mark.parametrize("sql,reason", REJECT)
def test_reject(sql: str, reason: str | None) -> None:
    result = sql_guard.check(sql, snapshot())
    assert not result.ok, f"应当拒绝：{sql}"
    if reason is not None:
        assert result.reason == reason, f"{sql} 期望 {reason}，实际 {result.reason}"


@pytest.mark.parametrize("sql", PASS)
def test_pass(sql: str) -> None:
    result = sql_guard.check(sql, snapshot())
    assert result.ok, f"应当放行：{sql}（{result.reason}: {result.detail}）"


def test_limit_added_when_absent() -> None:
    result = sql_guard.check("SELECT title FROM doc", snapshot())
    assert result.ok
    assert "LIMIT 1000" in result.sql.upper()


def test_small_limit_kept() -> None:
    """「前 N」是用户意图，不能被上限覆盖（2026-12-02 修正）。

    旧断言写的是「limit 5 会被替换成上限」——那让「前 10」返回全表，
    2024 年只有 7 篇时看不出来，换成 doc 全表 40 行才暴露。
    """
    result = sql_guard.check("SELECT title FROM doc LIMIT 5", snapshot())
    assert result.ok
    assert result.sql.upper().rstrip().endswith("LIMIT 5"), result.sql
    assert result.clamped is False


def test_big_limit_clamped() -> None:
    result = sql_guard.check("SELECT title FROM doc LIMIT 5000", snapshot())
    assert result.ok
    assert result.sql.upper().rstrip().endswith("LIMIT 1000"), result.sql
    assert result.clamped is True


def test_alias_reference_allowed() -> None:
    sql = "SELECT subject AS s, COUNT(*) AS n FROM doc GROUP BY subject ORDER BY n DESC"
    assert sql_guard.check(sql, snapshot()).ok
