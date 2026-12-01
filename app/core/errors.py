"""错误码与人话文案（技术文档 §4.1 C1、§8）。

错误码是**封闭集**：5 个，新增必须改契约 C1 并同步 `docs/spec`。
"""

from __future__ import annotations

# code -> 给用户看的一句话
MESSAGES: dict[str, str] = {
    "NOT_DATA_QUESTION": "这不是一个可以查询文献数据的问题",
    "SQL_REJECTED": "生成的 SQL 未通过只读检查",
    "SQL_EXEC_FAILED": "SQL 执行失败",
    "MODEL_OUTPUT_INVALID": "模型没有按要求返回结构",
    "TIMEOUT": "查询超时",
}

# 闸门 reason -> 给用户看的补充说明（C3 的 6 个 reason）
REASON_HINTS: dict[str, str] = {
    "PARSE": "SQL 语法无法解析",
    "MULTI": "一次只能执行一条语句",
    "NOT_READ": "只能查询，不能修改数据",
    "UNKNOWN_TABLE": "查询了不存在的表",
    "UNKNOWN_COLUMN": "查询了不存在的字段",
    "DANGEROUS_FUNC": "使用了被禁止的函数",
}


def message_for(code: str) -> str:
    return MESSAGES.get(code, "未知错误")


def hint_for(reason: str | None) -> str:
    return REASON_HINTS.get(reason or "", "")
