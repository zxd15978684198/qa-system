"""执行器：唯一在请求期建连的地方（AGENTS.md R-2）。

职责：加 1001 上限 → SET SESSION max_execution_time → 执行 → 切片判截断 → 类型映射。
"""

from __future__ import annotations

import datetime as dt
import time
from dataclasses import dataclass
from decimal import Decimal

import pymysql
import sqlglot
from pymysql.constants import FIELD_TYPE

from app.config import settings
from app.core.schema_labels import LABELS
from app.core.schema_provider import SchemaSnapshot, connect
from app.core.sql_guard import with_limit

_INT_TYPES = {
    FIELD_TYPE.TINY,
    FIELD_TYPE.SHORT,
    FIELD_TYPE.LONG,
    FIELD_TYPE.LONGLONG,
    FIELD_TYPE.INT24,
    FIELD_TYPE.YEAR,
}
_FLOAT_TYPES = {FIELD_TYPE.DECIMAL, FIELD_TYPE.NEWDECIMAL, FIELD_TYPE.FLOAT, FIELD_TYPE.DOUBLE}
_DATE_TYPES = {FIELD_TYPE.DATE, FIELD_TYPE.DATETIME, FIELD_TYPE.TIMESTAMP, FIELD_TYPE.TIME}


@dataclass(frozen=True)
class Column:
    name: str
    label: str
    type: str  # number | string | date


@dataclass(frozen=True)
class ExecResult:
    columns: list[Column]
    rows: list[list]
    row_count: int
    truncated: bool
    elapsed_ms: int


class ExecError(Exception):
    def __init__(self, code: str, detail: str) -> None:
        super().__init__(detail)
        self.code = code
        self.detail = detail


def _label_for(column: str, snapshot: SchemaSnapshot | None) -> str:
    col = column.lower()
    for table, cols in (snapshot.tables.items() if snapshot else []):
        if col in cols:
            return LABELS.get(table, {}).get(col, column)
    return column


# 聚合/函数列的中文标签：别名本身没有含义，按「它算的是哪个字段」来起名
_AGG_LABEL = {
    "COUNT": "数量",
    "SUM": "合计",
    "AVG": "平均",
    "MAX": "最大",
    "MIN": "最小",
}


def _source_column(expr) -> str | None:
    """沿 `.this` 链向下找第一个 exp.Column，取它的列名；COUNT(*) 返回 '*'。"""
    while expr is not None and not isinstance(expr, (sqlglot.exp.Column, sqlglot.exp.Star)):
        expr = getattr(expr, "this", None)
    if isinstance(expr, sqlglot.exp.Star):
        return "*"
    return expr.name if isinstance(expr, sqlglot.exp.Column) else None


def _label_for_expression(node, snapshot: SchemaSnapshot | None) -> str | None:
    """给 `COUNT(*) AS c` 这类列起中文名：聚合词 + 源字段标签；认不出返回 None。"""
    inner = node.this if isinstance(node, sqlglot.exp.Alias) else node
    if isinstance(inner, sqlglot.exp.Column):
        return None  # 普通列走 _label_for
    func_name = inner.sql_name() if hasattr(inner, "sql_name") else type(inner).__name__
    src = _source_column(inner.this)
    if func_name in _AGG_LABEL and src:
        # COUNT(*) 没有源字段，直接用聚合词（「数量」），不拼「·*」
        if src == "*":
            return _AGG_LABEL[func_name]
        src_label = _label_for(src, snapshot)
        return f"{_AGG_LABEL[func_name]}·{src_label}"
    # 外层函数包着聚合/日期函数（如 ROUND(AVG(x),2)、YEAR(DATE(t)））→ 剥一层再认
    wrapped = getattr(inner, "this", None)
    if wrapped is not None and hasattr(wrapped, "sql_name"):
        wname = wrapped.sql_name()
        wsrc = _source_column(wrapped.this)
        if wname in _AGG_LABEL and wsrc:
            if wsrc == "*":
                return _AGG_LABEL[wname]
            src_label = _label_for(wsrc, snapshot)
            return f"{_AGG_LABEL[wname]}·{src_label}"
    if isinstance(inner, (sqlglot.exp.TsOrDsToDate, sqlglot.exp.Year)):
        src_col = _source_column(inner.this)
        if src_col:
            return _label_for(src_col, snapshot)
    return None


def _column_labels(sql: str, desc, snapshot: SchemaSnapshot | None) -> list[str]:
    """按 SELECT 列顺序推导每个输出列的中文标签；解析失败则全部回退为原名。"""
    names = [str(d[0]) for d in desc]
    try:
        tree = sqlglot.parse_one(sql, read="mysql")
        nodes = list(tree.expressions)
    except Exception:  # noqa: BLE001 - 标签推导是尽力而为，不许影响查询本身
        return [_label_for(n, snapshot) for n in names]
    labels: list[str] = []
    for i, name in enumerate(names):
        label = None
        if i < len(nodes):
            try:
                label = _label_for_expression(nodes[i], snapshot)
            except Exception:  # noqa: BLE001
                label = None
        labels.append(label or _label_for(name, snapshot))
    return labels


def _type_of(code: int) -> str:
    if code in _INT_TYPES or code in _FLOAT_TYPES:
        return "number"
    if code in _DATE_TYPES:
        return "date"
    return "string"


def _jsonable(value, kind: str):
    if value is None:
        return None
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (dt.datetime, dt.date, dt.time)):
        return value.isoformat(sep=" ") if isinstance(value, dt.datetime) else value.isoformat()
    if isinstance(value, dt.timedelta):
        return str(value)
    if isinstance(value, (bytes, bytearray)):
        return value.decode("utf-8", "replace")
    return value


def _prepare(sql: str) -> str:
    """给查询加 LIMIT；非查询节点或解析失败时原样交给数据库裁决。

    `with_limit` 只能挂在 `Select`/`Union` 上：sqlglot 的 `Update`/`Delete`/`Create`
    没有 `.limit()`，硬加会抛 `AttributeError`；`SELECT ... INTO OUTFILE` 则直接解析失败。
    这两种情况必须把 SQL 原样发给 MySQL——闸门（R-1）已在请求期挡下写语句，这里是第二道
    防线，让只读账号自己报 1142 / 1227，而不是被本层提前挡掉或崩成 AttributeError。
    """
    try:
        limited, _ = with_limit(sql, settings.row_limit + 1)  # 多取一行，用来看有没有被截断
    except (sqlglot.errors.SqlglotError, AttributeError, TypeError, ValueError):
        return sql
    return limited


def run(sql: str, snapshot: SchemaSnapshot | None = None) -> ExecResult:
    started = time.perf_counter()
    try:
        limited = _prepare(sql)
    except Exception as exc:  # noqa: BLE001 - 本层出口只允许 ExecError，别把内部异常漏给 API
        raise ExecError("SQL_EXEC_FAILED", f"SQL 无法执行：{exc}") from exc
    try:
        with connect() as conn, conn.cursor() as cur:
            cur.execute("SET SESSION max_execution_time = %s", (settings.exec_timeout_ms,))
            cur.execute(limited)
            raw_rows = cur.fetchall()
            desc = cur.description or ()
    except pymysql.err.OperationalError as exc:
        code = exc.args[0] if exc.args else None
        if code == 3024:  # 超过 max_execution_time
            raise ExecError("TIMEOUT", f"查询超过 {settings.exec_timeout_ms} ms 被中断") from exc
        if code in (1142, 1143, 1044, 1227):  # 权限不足（命令/表/列/库/特定权限，如 FILE）
            raise ExecError("SQL_EXEC_FAILED", f"权限不足：{exc.args[-1]}") from exc
        raise ExecError("SQL_EXEC_FAILED", str(exc.args[-1] if exc.args else exc)) from exc
    except pymysql.err.MySQLError as exc:
        raise ExecError("SQL_EXEC_FAILED", str(exc.args[-1] if exc.args else exc)) from exc

    truncated = len(raw_rows) > settings.row_limit
    rows = raw_rows[: settings.row_limit]
    labels = _column_labels(limited, desc, snapshot)
    columns = [
        Column(
            name=str(d[0]),
            label=labels[i],
            type=_type_of(int(d[1])),
        )
        for i, d in enumerate(desc)
    ]
    data = [[_jsonable(v, c.type) for v, c in zip(row, columns)] for row in rows]
    return ExecResult(
        columns=columns,
        rows=data,
        row_count=len(data),
        truncated=truncated,
        elapsed_ms=int((time.perf_counter() - started) * 1000),
    )
