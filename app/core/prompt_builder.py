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
    "规则：只能生成只读 SELECT。\n"
    "**行数**：问题里出现「前 N」「Top N」「最高的 N 篇」时，必须写 `LIMIT N`；"
    "没指定条数时不要自己加 LIMIT（下游会补 1000 上限）。\n"
    "**相对时间口径（硬规则，不得自行发挥）**：\n"
    "  用户说「最近 N 天」「近 N 天」时，一律解释为**含今天在内的 N 个自然日**，"
    "写成 `DATE(列) BETWEEN DATE_SUB(CURDATE(), INTERVAL N-1 DAY) AND CURDATE()`。\n"
    "  禁止用 `NOW() - INTERVAL N DAY`（那是滚动 N×24 小时，会跨 N+1 个自然日），"
    "也禁止写成 `CURDATE() - N DAY`（那是 N+1 天）。\n"
    "  「本月」= `YEAR(列)=YEAR(CURDATE()) AND MONTH(列)=MONTH(CURDATE())`；"
    "「上月」= 同上但用 `DATE_SUB(CURDATE(), INTERVAL 1 MONTH)`；"
    "「今年」= `YEAR(列)=YEAR(CURDATE())`。\n"
    "  一律用 SQL 的 `CURDATE()`/`NOW()` 表达，**不要写死具体日期**（你不知道今天是几号）。\n"
    "**缺字段才拒答**：只有问题的**统计维度**（GROUP BY 或筛选条件）在 schema 里没有对应字段时，"
    "才回 success:false 并在 message 写明缺什么。判断标准是：换个写法还能回答，就别拒。\n"
    "  例：`doc` 只有 `publish_year`，问「上个月每个学科的文献数量」——月份维度不存在 → 拒答；\n"
    "  例：`doc` 没有日期列，问「本月下载量最高的前 5 篇」——没有月份可用，"
    "但问题本身能答（按累计下载量取前 5），**应当照常出 SQL**，并在 assumed 里写明"
    "「doc 无月份字段，按累计下载量排序」。\n"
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
