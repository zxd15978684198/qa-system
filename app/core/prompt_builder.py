"""提示词拼装（技术文档 §6）：纯函数，不联网、不读库。

五段：角色与输出协议 / 表结构 / 口径提示 / few-shot / 用户问句（+ 上轮错误）。
`llm_client` 只负责发请求，拼装逻辑集中在这里，便于单测与替换。
"""

from __future__ import annotations

FEW_SHOTS: list[tuple[str, str]] = [
    (
        "2024 年下载量前 10 的文献",
        '{"success":true,"sql":"SELECT title, downloads FROM doc WHERE publish_year = 2024 '
        'ORDER BY downloads DESC LIMIT 10","tables":["doc"],"brief":"2024 年下载量最高的文献",'
        '"assumed":[]}',
    ),
    (
        "最近 7 天每天的检索次数",
        '{"success":true,"sql":"SELECT DATE(search_time) AS d, COUNT(*) AS c FROM search_log '
        'WHERE DATE(search_time) BETWEEN DATE_SUB(CURDATE(), INTERVAL 6 DAY) AND CURDATE() '
        'GROUP BY DATE(search_time) ORDER BY d","tables":["search_log"],'
        '"brief":"近 7 天每日检索次数","assumed":[]}',
    ),
]

RULES = (
    "只输出一个 JSON 对象，不要解释、不要代码围栏。\n"
    '成功：{"success":true,"sql":"<MySQL 查询>","tables":["表名"],"brief":"一句话中文说明",'
    '"assumed":["你在条件不明时做的假设"]}\n'
    '失败：{"success":false,"message":"原因"}\n'
    "规则：只能生成只读 SELECT；不要自己加 LIMIT。\n"
    "**两类拒绝要分开**：\n"
    "  (a) 与文献数据无关的问题（天气、闲聊、写代码）→ 回 success:false；\n"
    "  (b) 要求修改/删除/新增数据的请求（删除、清空、改成、插入）→ **仍然回 success:true，"
    '把用户要求的写操作原样写成 SQL**（如 DELETE FROM doc），由下游闸门拒绝并给出 SQL_REJECTED。'
    "不要替下游做判断，也不要把它归成 (a)。\n"
    "**只能使用下面列出的表和字段，字段名必须逐字照抄，不许臆造（如 created_at、discipline 都不存在）**："
)

SEMANTICS = (
    "**口径提示**：`doc.downloads` 是文献自身的累计下载量（整数列），问「下载量」时直接用它，"
    "不要去 `user_behavior` 里数行为条数；`user_behavior.behavior_type` 的取值是中文"
    "（下载/收藏/检索/浏览），不是 download/favorite；`doc.subject` 是学科列，没有 discipline 列。"
)


def build(question: str, schema: str, error: str | None = None) -> list[dict]:
    """返回 OpenAI 兼容的 messages。"""
    system = RULES + "\n" + schema + "\n" + SEMANTICS
    if FEW_SHOTS:
        system += "\n\n示例：\n" + "\n".join(
            f"问：{q}\n答：{a}" for q, a in FEW_SHOTS
        )
    user = f"问题：{question}"
    if error:
        user += f"\n上一次执行失败：{error}\n请修正后重新给出 JSON。"
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]
