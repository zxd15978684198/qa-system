"""图表规则引擎（技术文档 C5）：只认四类，判不出就降级 table。"""

from __future__ import annotations

from app.core.executor import Column

TABLE = "table"
BAR = "bar"
LINE = "line"
METRIC = "metric"


def choose(columns: list[Column], rows: list[list]) -> dict:
    if not rows:
        return {"type": TABLE, "x": None, "y": None}

    numbers = [c for c in columns if c.type == "number"]
    dates = [c for c in columns if c.type == "date"]
    texts = [c for c in columns if c.type == "string"]

    if len(rows) == 1 and len(numbers) >= 1:
        return {"type": METRIC, "x": None, "y": numbers[0].name}
    if dates and numbers:
        return {"type": LINE, "x": dates[0].name, "y": numbers[0].name}
    if texts and numbers and len(rows) <= 20:
        return {"type": BAR, "x": texts[0].name, "y": numbers[0].name}
    return {"type": TABLE, "x": None, "y": None}
