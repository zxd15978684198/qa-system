"""C5 图表契约：4 类输入 → 4 个 chart.type，外加 1 类降级（技术文档 §4.5）。"""

from __future__ import annotations

import pytest

from app.core.chart_selector import choose
from app.core.executor import Column


def col(name: str, type_: str, label: str = "") -> Column:
    return Column(name=name, label=label or name, type=type_)


def test_single_number_is_metric():
    """1 行 1 列数字 → metric（指标卡）。"""
    chart = choose([col("c", "number")], [[42]])
    assert chart["type"] == "metric"
    assert chart["y"] == "c"


def test_date_plus_number_is_line():
    """日期维 + 数字 → line。"""
    chart = choose(
        [col("d", "date"), col("c", "number")],
        [["2026-11-25", 144], ["2026-11-26", 145]],
    )
    assert chart["type"] == "line"
    assert chart["x"] == "d"
    assert chart["y"] == "c"


def test_category_plus_number_is_bar():
    """类别 + 度量 → bar。"""
    chart = choose(
        [col("subject", "string"), col("doc_count", "number")],
        [["计算机科学", 8], ["图书情报", 7]],
    )
    assert chart["type"] == "bar"
    assert chart["x"] == "subject"
    assert chart["y"] == "doc_count"


def test_no_number_column_falls_back_to_table():
    """没有数字列 → table（降级）。"""
    chart = choose(
        [col("title", "string"), col("authors", "string")],
        [["中文问答系统的检索增强方法", "张三"]],
    )
    assert chart["type"] == "table"


def test_too_many_rows_falls_back_to_table():
    """类别行数超过阈值 → table（避免柱子挤成一团）。"""
    rows = [[f"类别{i}", i] for i in range(50)]
    chart = choose([col("k", "string"), col("v", "number")], rows)
    assert chart["type"] == "table"


def test_empty_rows_falls_back_to_table():
    chart = choose([col("k", "string"), col("v", "number")], [])
    assert chart["type"] == "table"


def test_chart_keys_are_exactly_three():
    """C5：chart 只有 type/x/y 三个键。"""
    chart = choose([col("d", "date"), col("c", "number")], [["2026-11-25", 1]])
    assert set(chart) == {"type", "x", "y"}
