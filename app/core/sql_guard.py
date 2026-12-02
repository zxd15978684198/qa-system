"""只读闸门：六道，全部在建连之前（AGENTS.md R-1 / 技术文档 C3）。

顺序：`/*!` 挡下 → 剥尾分号 → 语句数 → 顶层类型 → 表名 → 字段名 → 危险函数/写文件 → 加 LIMIT。
`FOR UPDATE` / `LOCK IN SHARE MODE` 是已知漏网（技术文档 §12 U7），靠 reader 账号兜底。
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import sqlglot
from sqlglot import exp

from app.config import settings
from app.core.schema_provider import SchemaSnapshot

DIALECT = "mysql"

DANGEROUS_FUNCS = frozenset({"LOAD_FILE", "SLEEP", "BENCHMARK"})
FORBIDDEN_SCHEMAS = frozenset({"information_schema", "mysql", "performance_schema", "sys"})
_WRITE_FILE = re.compile(r"\bINTO\s+(OUT|DUMP)FILE\b", re.IGNORECASE)
_TOP_OK = (exp.Select, exp.Union, exp.Subquery)


class Reason:
    PARSE = "PARSE"
    MULTI = "MULTI"
    NOT_READ = "NOT_READ"
    UNKNOWN_TABLE = "UNKNOWN_TABLE"
    UNKNOWN_COLUMN = "UNKNOWN_COLUMN"
    DANGEROUS_FUNC = "DANGEROUS_FUNC"


@dataclass(frozen=True)
class GuardResult:
    ok: bool
    sql: str = ""
    reason: str | None = None
    detail: str = ""
    tables: tuple[str, ...] = ()
    clamped: bool = False


def _fail(reason: str, detail: str) -> GuardResult:
    return GuardResult(ok=False, reason=reason, detail=detail)


def strip_semicolons(sql: str) -> str:
    return sql.strip().rstrip(";").strip()


def with_limit(sql: str, n: int) -> tuple[str, bool]:
    """在最外层设 LIMIT 上限；返回 (新 SQL, 是否发生了改写)。

    语义是「上限」不是「固定值」：
    - 没写 LIMIT → 补 `n`；
    - 写了 `LIMIT m` 且 `m <= n` → **原样保留**（用户要「前 5」就给 5 条）；
    - 写了 `LIMIT m` 且 `m > n` → 压到 `n`，并标记改写（防爆内存的兜底）。

    早先的实现把任何 LIMIT 都覆盖成 `n`，导致「前 10」返回全表——2024 年只有 7 篇
    文献时看不出来，换成 `doc` 全表（40 行）才暴露。
    """
    expr = sqlglot.parse_one(sql, read=DIALECT)
    limit = expr.args.get("limit")
    if limit is None:
        return expr.limit(n).sql(dialect=DIALECT), False

    old = limit.expression
    # 非字面量（如 `LIMIT ?`）无法比较大小，按上限压平，保守处理。
    if not (isinstance(old, exp.Literal) and old.is_int):
        expr.set("limit", exp.Limit(expression=exp.Literal.number(n)))
        return expr.sql(dialect=DIALECT), True

    if int(old.this) <= n:
        return expr.sql(dialect=DIALECT), False

    expr.set("limit", exp.Limit(expression=exp.Literal.number(n)))
    return expr.sql(dialect=DIALECT), True


def check(sql: str, snapshot: SchemaSnapshot) -> GuardResult:
    raw = strip_semicolons(sql or "")
    if not raw:
        return _fail(Reason.PARSE, "空 SQL")

    # 闸门 0：MySQL 可执行注释会绕过解析期检查，先挡
    if "/*!" in raw:
        return _fail(Reason.PARSE, "包含可执行注释 /*! */")

    # 闸门 1：单语句 + 可解析
    try:
        statements = sqlglot.parse(raw, read=DIALECT)
    except Exception as exc:  # noqa: BLE001 - 解析器异常一律视为不可解析
        return _fail(Reason.PARSE, f"解析失败：{exc}")
    if len(statements) != 1 or statements[0] is None:
        return _fail(Reason.MULTI if len(statements) > 1 else Reason.PARSE, "必须且只能有一条语句")
    top = statements[0]

    # 闸门 2：顶层只读
    if not isinstance(top, _TOP_OK):
        return _fail(Reason.NOT_READ, f"顶层语句是 {type(top).__name__}，只允许查询")

    # 闸门 3：表名白名单（先收全部，再整体减去 CTE 别名）
    cte_aliases = {c.alias_or_name.lower() for c in top.find_all(exp.CTE) if c.alias_or_name}
    # 派生表别名（`FROM (SELECT …) t`）与 CTE 名一样指向查询体、不是真实表：
    # 限定列 `t.title` 时不能拿 `t` 去查快照（POC-02 样本 P08 / P11 的误杀）。
    virtual_aliases = cte_aliases | {
        sq.alias_or_name.lower() for sq in top.find_all(exp.Subquery) if sq.alias_or_name
    }
    tables: list[str] = []
    for t in top.find_all(exp.Table):
        name = (t.name or "").lower()
        if not name or name in cte_aliases:
            continue
        db = (t.db or "").lower()
        if db in FORBIDDEN_SCHEMAS:
            return _fail(Reason.UNKNOWN_TABLE, f"禁止访问系统库 {db}")
        if not snapshot.has_table(name):
            return _fail(Reason.UNKNOWN_TABLE, f"表不在白名单：{name}")
        tables.append(name)

    # 闸门 4：字段白名单（别名 → 真表；`*` 按整表放行）
    alias_map: dict[str, str] = {}
    for t in top.find_all(exp.Table):
        name = (t.name or "").lower()
        if name in cte_aliases or not name:
            continue
        alias_map[(t.alias_or_name or name).lower()] = name
    # SELECT 里定义出来的别名（如 `AS 日期`）允许在 ORDER BY / GROUP BY 里被再次引用
    alias_names = {(a.alias or "").lower() for a in top.find_all(exp.Alias)} - {""}
    for col in top.find_all(exp.Column):
        col_name = (col.name or "").lower()
        if not col_name or col_name == "*" or col_name in alias_names:
            continue
        prefix = (col.table or "").lower()
        if prefix:
            if prefix in virtual_aliases:
                # CTE / 派生表的列由它们各自的 SELECT 负责校验，这里查不到真实表
                continue
            real = alias_map.get(prefix, prefix)
            if not snapshot.has_table(real):
                return _fail(Reason.UNKNOWN_TABLE, f"表别名指向未知表：{prefix}")
            if not snapshot.has_column(real, col_name):
                return _fail(Reason.UNKNOWN_COLUMN, f"{real}.{col_name} 不在白名单")
        elif not snapshot.any_table_has(col_name):
            return _fail(Reason.UNKNOWN_COLUMN, f"字段不在白名单：{col_name}")

    # 闸门 5：危险函数 / 写文件
    funcs = {(f.name or "").upper() for f in top.find_all(exp.Anonymous)}
    hit = funcs & DANGEROUS_FUNCS
    if hit:
        return _fail(Reason.DANGEROUS_FUNC, f"危险函数：{sorted(hit)}")
    if _WRITE_FILE.search(raw):
        return _fail(Reason.DANGEROUS_FUNC, "包含 INTO OUTFILE / DUMPFILE")

    # 闸门 6：最外层 LIMIT
    limited, clamped = with_limit(raw, settings.row_limit)
    return GuardResult(ok=True, sql=limited, tables=tuple(sorted(set(tables))), clamped=clamped)
