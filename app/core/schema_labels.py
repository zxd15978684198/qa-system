"""字段中文标签：脚本里没有 COMMENT（历史原因），标签在这里人工维护。

改这里必须同时改 `db/expected.json` 的 field_count（AGENTS.md §10 第 2 条）。
"""

from __future__ import annotations

LABELS: dict[str, dict[str, str]] = {
    "doc": {
        "id": "文献ID",
        "title": "标题",
        "authors": "作者",
        "subject": "学科",
        "publish_year": "出版年份",
        "downloads": "下载量",
        "citations": "引用次数",
    },
    "app_user": {
        "id": "用户ID",
        "name": "姓名",
        "org": "机构",
        "user_type": "用户类型",
        "register_time": "注册时间",
    },
    "search_log": {
        "id": "检索ID",
        "user_id": "用户ID",
        "keyword": "检索词",
        "search_type": "检索类型",
        "result_count": "结果数",
        "search_time": "检索时间",
        "channel": "渠道",
    },
    "user_behavior": {
        "id": "行为ID",
        "user_id": "用户ID",
        "behavior_type": "行为类型",
        "target_id": "目标文献ID",
        "ip": "来源IP",
        "create_time": "行为时间",
    },
}

FIELD_COUNT = sum(len(v) for v in LABELS.values())
