"""聚合列中文标签推导（PRD §5a-3）：`COUNT(*) AS c` 的列头不能是 `c`。"""

from app.core.executor import _column_labels
from app.core.schema_labels import LABELS
from app.core.schema_provider import SchemaSnapshot

SNAP = SchemaSnapshot(tables={t: frozenset(c) for t, c in LABELS.items()})


class _Desc:
    """只提供 cursor.description 的第 0 项（列名）。"""

    def __init__(self, name: str) -> None:
        self._t = (name,)

    def __getitem__(self, i: int):
        return self._t[i]


def labels(sql: str, names: list[str]) -> list[str]:
    return _column_labels(sql, [_Desc(n) for n in names], SNAP)


def test_count_star_gets_count_label():
    assert labels("SELECT COUNT(*) AS c FROM search_log", ["c"]) == ["数量·*"]


def test_date_function_keeps_source_column_label():
    assert labels("SELECT DATE(search_time) AS d FROM search_log", ["d"]) == ["检索时间"]


def test_avg_gets_avg_prefix_with_source_label():
    got = labels("SELECT AVG(downloads) AS avg_downloads FROM doc", ["avg_downloads"])
    assert got == ["平均·下载量"]


def test_plain_column_still_uses_label_for():
    got = labels("SELECT title, downloads FROM doc", ["title", "downloads"])
    assert got == ["标题", "下载量"]


def test_mixed_select_all_labeled():
    sql = "SELECT subject, COUNT(*) AS doc_count, AVG(downloads) AS avg_downloads FROM doc GROUP BY subject"
    got = labels(sql, ["subject", "doc_count", "avg_downloads"])
    assert got == ["学科", "数量·*", "平均·下载量"]


def test_nested_round_avg_is_unwrapped():
    got = labels("SELECT ROUND(AVG(downloads), 2) AS r FROM doc", ["r"])
    assert got == ["平均·下载量"]


def test_count_distinct_falls_back_to_alias():
    # DISTINCT 没有单一源列，认不出 → 回退别名本身
    assert labels("SELECT COUNT(DISTINCT subject) AS n FROM doc", ["n"]) == ["n"]


def test_unparseable_sql_falls_back_to_names():
    bad = "this is not sql at all ;;;"
    got = _column_labels(bad, [_Desc("x"), _Desc("y")], SNAP)
    assert got == ["x", "y"]


def test_column_count_mismatch_is_safe():
    # 解析出的节点数与 description 不一致时，多出的列回退原名，不抛异常
    got = _column_labels("SELECT 1", [_Desc("a"), _Desc("b"), _Desc("c")], SNAP)
    assert got == ["a", "b", "c"]
