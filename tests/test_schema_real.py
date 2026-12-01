"""P1 集成测试：标签表必须与**真实库**逐字一致（技术文档 §2.1、§2.2）。

为什么单独有这个文件：`test_schema_provider.py` 用 `LABELS` 自己造 snapshot，
两边同源，字段名全错也测不出来（真实踩过：5 个字段名与 `db/init.sql` 不符，
因为 `load_snapshot()` 当时只比字段总数，两边都是 25 就放行）。

这个文件**只连真实库**，不 mock。需要 `qa-mysql` 在 3307 上 healthy。
"""

from __future__ import annotations

import pytest

from app.core.schema_labels import FIELD_COUNT, LABELS
from app.core.schema_provider import load_snapshot

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def snapshot():
    return load_snapshot()


def test_real_tables_match_labels(snapshot):
    """真实库的表集合 == 标签表的表集合。"""
    assert set(snapshot.tables) == set(LABELS)


def test_real_columns_match_labels_per_table(snapshot):
    """逐表比字段集合——这是总数校验发现不了的那一层。"""
    problems = []
    for table in sorted(LABELS):
        real = set(snapshot.tables.get(table, frozenset()))
        label = set(LABELS[table])
        if real != label:
            problems.append(
                f"{table}: 库有标签无 {sorted(real - label)}，标签有库无 {sorted(label - real)}"
            )
    assert not problems, "标签表与真实库不一致：" + "；".join(problems)


def test_real_field_count_is_25(snapshot):
    assert snapshot.field_count == FIELD_COUNT == 25


def test_prompt_text_uses_real_column_names(snapshot):
    """提示词里出现的字段名必须都是真实库里的，不能有臆造字段。"""
    text = snapshot.to_prompt_text()
    for table, cols in snapshot.tables.items():
        for col in cols:
            assert col in text, f"提示词缺真实字段 {table}.{col}"
    # 反向：标签表里不该有真实库没有的字段（上面已逐表比过，这里再钉一次典型错名）
    for wrong in ("role", "action_type", "action_time", "duration"):
        assert f" {wrong} " not in text and f"({wrong} " not in text, f"提示词里出现臆造字段 {wrong}"


def test_reader_cannot_write(snapshot):
    """R-3：应用连库用的 reader 只能读。"""
    from app.core.schema_provider import connect

    with connect() as conn, conn.cursor() as cur:
        with pytest.raises(Exception) as exc:
            cur.execute("UPDATE doc SET downloads = 0 WHERE id = 1")
        assert "1142" in str(exc.value) or "denied" in str(exc.value).lower()
