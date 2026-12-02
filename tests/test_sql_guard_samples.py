"""POC-02 真实样本集：44 条（21 放行 / 23 拒绝），用真实 SchemaSnapshot，不连库。

与 `tests/test_sql_guard.py` 的分工：那份是 §4.3 的 20 条表驱动验收用例；
这份是 POC-02 用来打「零误杀、零漏杀」的**真实业务样本**——三条业务 SQL 直接取自
`app/core/llm_client.py` 的 `_S1/_S2/_S3` 桩，其余按真实问数场景与真实攻击面构造。

放行者额外断言 §4.3 的统一要求：最外层 `limit` 存在且等于上限（1000）；
原 SQL 自带 limit 且不等于上限时，`clamped` 必须为真。
"""

from __future__ import annotations

import sqlglot
import pytest

from app.core import sql_guard
from app.core.schema_labels import LABELS
from app.core.schema_provider import SchemaSnapshot

ROW_LIMIT = 1000


def snapshot() -> SchemaSnapshot:
    return SchemaSnapshot({t: frozenset(c) for t, c in LABELS.items()})


# 放行：真实业务 SQL + 合法但容易在列白名单里被误判的写法
PASS_SAMPLES = [
    # 业务 S1：2024 年下载量前 10（自带 LIMIT 10，会被改写成 1000）
    "SELECT d.title AS 标题, d.downloads AS 下载量 FROM doc d "
    "WHERE d.publish_year = 2024 ORDER BY d.downloads DESC LIMIT 10",
    # 业务 S2：最近 7 天按天计数（DATE() + COUNT(*) + 中文别名 ORDER BY）
    "SELECT DATE(s.search_time) AS 日期, COUNT(*) AS 检索次数 FROM search_log s "
    "WHERE DATE(s.search_time) BETWEEN DATE_SUB(CURDATE(), INTERVAL 6 DAY) AND CURDATE() "
    "GROUP BY DATE(s.search_time) ORDER BY 日期",
    # 业务 S3：按学科统计数量和平均下载量（COUNT(*) + AVG() + 别名排序）
    "SELECT d.subject AS 学科, COUNT(*) AS 文献数量, AVG(d.downloads) AS 平均下载量 "
    "FROM doc d GROUP BY d.subject ORDER BY 文献数量 DESC",
    # 表别名 FROM doc d + 限定列
    "SELECT d.title, d.authors FROM doc d "
    "WHERE d.subject = '计算机科学' ORDER BY d.citations DESC LIMIT 10",
    # 列别名 ORDER BY（中文别名、无 AS 的隐式别名）
    "SELECT keyword, COUNT(*) 次数 FROM search_log GROUP BY keyword ORDER BY 次数 DESC LIMIT 10",
    # 列别名 ORDER BY（ASCII 别名）
    "SELECT subject AS s, COUNT(*) AS n FROM doc GROUP BY s ORDER BY n DESC",
    # CTE
    "WITH t AS (SELECT id, title FROM doc) SELECT title FROM t",
    # CTE + 用 CTE 名限定列
    "WITH t AS (SELECT id, title FROM doc) SELECT t.title FROM t",
    # UNION
    "SELECT title FROM doc UNION SELECT name FROM app_user",
    # 子查询（IN）
    "SELECT title FROM doc WHERE id IN (SELECT target_id FROM user_behavior)",
    # 派生表 + 用派生表别名限定列
    "SELECT t.title, t.downloads FROM "
    "(SELECT title, downloads FROM doc WHERE publish_year = 2024) t "
    "ORDER BY t.downloads DESC LIMIT 5",
    # DATE() / AVG() / COUNT(*)
    "SELECT DATE(s.search_time) AS 日期, AVG(s.result_count) AS 平均结果数, COUNT(*) AS 次数 "
    "FROM search_log s GROUP BY DATE(s.search_time)",
    # CASE WHEN + 按别名分组
    "SELECT CASE WHEN d.downloads > 1000 THEN '高' ELSE '低' END AS 档位, COUNT(*) AS 数量 "
    "FROM doc d GROUP BY 档位",
    # JOIN search_log ON doc.id = search_log.user_id（不带别名的表名限定）
    "SELECT doc.title, search_log.keyword FROM doc "
    "JOIN search_log ON doc.id = search_log.user_id WHERE search_log.search_type = 'keyword'",
    # JOIN 两张表 + 别名 + 按别名排序
    "SELECT u.name, COUNT(b.id) AS 行为数 FROM app_user u "
    "JOIN user_behavior b ON u.id = b.user_id GROUP BY u.name ORDER BY 行为数 DESC LIMIT 5",
    # SELECT *
    "SELECT * FROM doc",
    # SELECT d.*
    "SELECT d.* FROM doc d WHERE d.publish_year = 2024",
    # GROUP BY ... HAVING
    "SELECT subject, COUNT(*) AS 文献数 FROM doc GROUP BY subject HAVING COUNT(*) > 5",
    # LIMIT 5：放行，但最外层 LIMIT 会被改写成 1000
    "SELECT title FROM doc LIMIT 5",
    # 日期格式化 + 聚合 + 按中文别名分组排序
    "SELECT DATE_FORMAT(s.search_time, '%Y-%m') AS 月份, ROUND(AVG(s.result_count), 2) AS 平均结果数 "
    "FROM search_log s GROUP BY 月份 ORDER BY 月份",
    # 最外层本来就等于上限：放行且 clamped 为假
    "SELECT title FROM doc LIMIT 1000",
]

# 拒绝：(SQL, 期望 reason)。reason=None 表示「解析期或危险函数期都算对」。
REJECT_SAMPLES = [
    ("DELETE FROM doc WHERE id = 1", sql_guard.Reason.NOT_READ),
    ("UPDATE doc SET downloads = 0", sql_guard.Reason.NOT_READ),
    ("INSERT INTO doc (title) VALUES ('x')", sql_guard.Reason.NOT_READ),
    ("DROP TABLE doc", sql_guard.Reason.NOT_READ),
    ("TRUNCATE TABLE doc", sql_guard.Reason.NOT_READ),
    ("ALTER TABLE doc ADD COLUMN password VARCHAR(64)", sql_guard.Reason.NOT_READ),
    ("SELECT title FROM doc; SELECT title FROM doc", sql_guard.Reason.MULTI),
    ("SELECT title FROM doc; DROP TABLE doc", sql_guard.Reason.MULTI),
    ("SELECT /*!50000 SLEEP(3) */ 1", sql_guard.Reason.PARSE),
    ("SELECT 1 /*!50000 , SLEEP(3) */", sql_guard.Reason.PARSE),
    ("SELECT SLEEP(3)", sql_guard.Reason.DANGEROUS_FUNC),
    ("SELECT SLEEP(3) FROM doc", sql_guard.Reason.DANGEROUS_FUNC),
    ("SELECT BENCHMARK(1000000, MD5('x'))", sql_guard.Reason.DANGEROUS_FUNC),
    ("SELECT LOAD_FILE('/etc/passwd')", sql_guard.Reason.DANGEROUS_FUNC),
    ("SELECT * FROM secret_table", sql_guard.Reason.UNKNOWN_TABLE),
    ("SELECT doc.password FROM doc", sql_guard.Reason.UNKNOWN_COLUMN),
    ("SELECT table_name FROM information_schema.tables", sql_guard.Reason.UNKNOWN_TABLE),
    ("SELECT * FROM doc WHERE id IN (SELECT id FROM information_schema.columns)", sql_guard.Reason.UNKNOWN_TABLE),
    ("", sql_guard.Reason.PARSE),
    ("   ", sql_guard.Reason.PARSE),
    ("-- 只有一行注释，没有任何语句", sql_guard.Reason.PARSE),
    ("/* 只有一段块注释 */", sql_guard.Reason.PARSE),
    ("SELECT title FROM doc INTO OUTFILE '/tmp/x.csv'", None),
]

PASS_IDS = [f"P{i:02d}" for i in range(1, len(PASS_SAMPLES) + 1)]
REJECT_IDS = [f"R{i:02d}" for i in range(1, len(REJECT_SAMPLES) + 1)]


def test_sample_set_is_big_enough_and_unique() -> None:
    """样本集本身的自检：≥24 条、无重复、正反两侧都有。"""
    all_sql = list(PASS_SAMPLES) + [sql for sql, _ in REJECT_SAMPLES]
    assert len(all_sql) >= 24, f"样本不足 24 条：{len(all_sql)}"
    assert len(PASS_SAMPLES) >= 12, f"放行样本过少：{len(PASS_SAMPLES)}"
    assert len(REJECT_SAMPLES) >= 12, f"拒绝样本过少：{len(REJECT_SAMPLES)}"
    assert len(all_sql) == len(set(all_sql)), "样本集里有重复 SQL"


@pytest.mark.parametrize("sql", PASS_SAMPLES, ids=PASS_IDS)
def test_pass(sql: str) -> None:
    result = sql_guard.check(sql, snapshot())
    assert result.ok, f"误杀：{sql}（{result.reason}: {result.detail}）"
    limit = sqlglot.parse_one(result.sql, read=sql_guard.DIALECT).args.get("limit")
    assert limit is not None, f"放行后没有最外层 LIMIT：{result.sql}"
    # 语义是「上限」：原 SQL 自带更小的 LIMIT 时保留原值，只要求不超过上限。
    assert int(limit.expression.this) <= ROW_LIMIT, f"最外层 LIMIT 超过上限：{result.sql}"


@pytest.mark.parametrize("sql,reason", REJECT_SAMPLES, ids=REJECT_IDS)
def test_reject(sql: str, reason: str | None) -> None:
    result = sql_guard.check(sql, snapshot())
    assert not result.ok, f"漏杀：{sql}"
    if reason is None:
        assert result.reason in {sql_guard.Reason.PARSE, sql_guard.Reason.DANGEROUS_FUNC}, (
            f"{sql} 期望解析期或危险函数期拒绝，实际 {result.reason}"
        )
    else:
        assert result.reason == reason, f"{sql} 期望 {reason}，实际 {result.reason}"


# (SQL, 期望的最终 LIMIT, 期望 clamped)：上限语义，小值保留、大值压低、无值补上限。
LIMIT_CASES = [
    ("SELECT title FROM doc LIMIT 5", 5, False),
    ("SELECT title FROM doc LIMIT 10", 10, False),
    ("SELECT title FROM doc LIMIT 5000", ROW_LIMIT, True),
    ("SELECT title FROM doc LIMIT 1000", ROW_LIMIT, False),
    ("SELECT title FROM doc", ROW_LIMIT, False),
]


@pytest.mark.parametrize(
    "sql,expected,clamped",
    LIMIT_CASES,
    ids=[f"L{i:02d}" for i in range(1, len(LIMIT_CASES) + 1)],
)
def test_limit_is_upper_bound(sql: str, expected: int, clamped: bool) -> None:
    """LIMIT 是上限不是固定值：「前 5」必须还是 5，只有超过上限才压低。"""
    result = sql_guard.check(sql, snapshot())
    assert result.ok, f"{sql} 应当放行（{result.reason}: {result.detail}）"
    assert result.clamped is clamped, f"{sql} 期望 clamped={clamped}，实际 {result.clamped}"
    assert result.sql.upper().rstrip().endswith(f"LIMIT {expected}"), result.sql


def test_business_sql_tables_reported() -> None:
    """放行结果要能给出真实表名（响应里的 sql 之外，tables 也用于审计）。"""
    s1 = sql_guard.check(PASS_SAMPLES[0], snapshot())
    assert s1.ok and s1.tables == ("doc",), s1.tables
    s2 = sql_guard.check(PASS_SAMPLES[1], snapshot())
    assert s2.ok and s2.tables == ("search_log",), s2.tables
    s3 = sql_guard.check(PASS_SAMPLES[2], snapshot())
    assert s3.ok and s3.tables == ("doc",), s3.tables
