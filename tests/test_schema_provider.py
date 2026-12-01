"""P1 契约：25 条中文标签、4 张表，且 M-Schema 文本里字段名齐全（技术文档 §5、§2.2）。

不连数据库：用构造的 snapshot。
"""

from __future__ import annotations

from app.core.schema_labels import FIELD_COUNT, LABELS
from app.core.schema_provider import SchemaSnapshot

EXPECTED_TABLES = {"doc", "app_user", "search_log", "user_behavior"}


def test_labels_cover_four_tables():
    assert set(LABELS) == EXPECTED_TABLES


def test_field_count_is_25():
    total = sum(len(cols) for cols in LABELS.values())
    assert total == FIELD_COUNT == 25


def test_per_table_field_counts():
    """与技术文档 §2.2 的 7 / 5 / 7 / 6 一致。"""
    assert {t: len(c) for t, c in LABELS.items()} == {
        "doc": 7,
        "app_user": 5,
        "search_log": 7,
        "user_behavior": 6,
    }


def _snapshot() -> SchemaSnapshot:
    tables = {
        table: frozenset(cols)
        for table, cols in LABELS.items()
    }
    return SchemaSnapshot(tables=tables)


def test_prompt_text_contains_all_tables_and_columns():
    text = _snapshot().to_prompt_text()
    for table, cols in LABELS.items():
        assert table in text, f"缺表 {table}"
        for name in cols:
            assert name in text, f"缺字段 {table}.{name}"


def test_prompt_text_contains_chinese_labels():
    """中文标签要进提示词，否则模型不知道 downloads 是「下载量」。"""
    text = _snapshot().to_prompt_text()
    assert "下载量" in text
    assert "学科" in text


def test_labels_match_real_schema():
    """标签表的键必须与 db/init.sql 的真实字段名逐字一致。

    只比总数是不够的：两边都是 25 时，字段名全错也发现不了（真实踩过）。
    """
    expected = {
        "doc": {"id", "title", "authors", "subject", "publish_year", "downloads", "citations"},
        "app_user": {"id", "name", "org", "user_type", "register_time"},
        "search_log": {"id", "user_id", "keyword", "search_type", "result_count", "search_time", "channel"},
        "user_behavior": {"id", "user_id", "behavior_type", "target_id", "ip", "create_time"},
    }
    for table, cols in expected.items():
        assert set(LABELS[table]) == cols, f"{table} 字段名与 db/init.sql 不一致"


def test_snapshot_is_frozen():
    """快照不可变：启动期取一次，运行期不许被改（R-2 的配套约束）。"""
    snap = _snapshot()
    try:
        snap.tables = {}  # type: ignore[misc]
    except Exception:
        return
    raise AssertionError("SchemaSnapshot 应当是不可变的")
