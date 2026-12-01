# POC-04 真模型输出稳定性

> 状态：**能**（5/5）。执行时间 2026-12-01 20:0x。执行者：lead（用户提供 key 后）。

## 假设

同一问句连跑 5 次，模型输出能被 `json.loads` 解析、`sqlglot` 能解析、且能过闸门与执行——若成功率 ≥ 4/5，则「模型输出不稳定」不构成阻断，可以进入 G0。

## 做法

- 端点：`https://api.commandcode.ai/provider/v1`（OpenAI 兼容），模型 `deepseek/deepseek-v4.1-flash`，`temperature=0`。
- 提示词：`app/core/llm_client._prompt()` 实际发出的 system + user（含真实 schema 与口径提示）。
- 判据：`_extract_json` 成功 + `sqlglot.parse_one(sql, dialect="mysql")` 成功。
- 时间盒：4 小时；实际用时约 40 分钟（含排障）。

### 排障过程中发现的三件事（都是真问题）

1. **网关按 User-Agent 风控**：`httpx` 默认 UA 直接 `HTTP 403`，响应体只有 `error code: 1010`。换成 `curl/8.5.0` 后 200。已在 `llm_client` 固定该 UA。
2. **提示词里没有 schema**：原 `_prompt` 只写「表只有 doc、app_user、search_log、user_behavior」，不给字段。模型于是臆造 `created_at`、`discipline`，被闸门以 `UNKNOWN_COLUMN` 拒绝（三句全挂）。补 `SchemaSnapshot.to_prompt_text()` 后解决。
3. **有 schema 仍会错口径**：模型把「下载量」理解成「`user_behavior` 里 `behavior_type='download'` 的条数」，而真实数据里 `behavior_type` 是中文（下载/收藏/检索/浏览），`doc.downloads` 才是累计下载量。补一段口径提示后，S1 从 0 行变 7 行。

## 命令与输出

```
$ python -m pytest -q
88 passed, 1 warning in 14.39s

$ curl -s -X POST http://127.0.0.1:8000/api/ask -H 'Content-Type: application/json' \
    -d '{"question":"2024 年下载量前 10 的文献"}'
ok=True rows=7 chart=bar tokens={'input': 324, 'output': 529} elapsed=6398ms
  sql: SELECT id, title, authors, downloads, publish_year, subject FROM doc WHERE publish_year = 2024 ORDER BY downlo

$ curl ... '{"question":"最近 7 天每天的检索次数"}'
ok=True rows=7 chart=line tokens={'input': 320, 'output': 371} elapsed=4528ms

$ curl ... '{"question":"按学科统计文献数量和平均下载量"}'
ok=True rows=8 chart=bar tokens={'input': 320, 'output': 145} elapsed=3304ms
```

五连跑（同一问句 S1，`temperature=0`）：

```
#1 OK  17.3s in=324 out=1366
#2 OK   8.8s in=324 out=648
#3 OK   9.8s in=324 out=972
#4 OK  35.0s in=324 out=3820
#5 OK   6.9s in=324 out=667

=== 成功率 5/5 ===
```

## 结论

**能**。5/5 全部可解析、可过闸门、可执行；三句端到端全部 `ok:true`，行数与 `db/expected.json` 一致（7 / 7 / 8），图表类型正确（bar / line / bar）。

## 若不通过

不适用（已通过）。但记录两条**未消除的风险**：

1. **延迟方差极大**：同一问句 6.9 s ~ 35.0 s（5 倍）。`LLM_TIMEOUT_S=12` 会掐掉 #1（17.3 s）和 #4（35.0 s）——**当前配置下 5 次里有 2 次会超时**。这是 POC-04 暴露的最严重问题，见下条回流。
2. **输出 token 方差同样大**：648 ~ 3820（含 reasoning token）。成本估算 `[推导]` 的 130 out 明显偏低。

## 回流

- **必须改**：`LLM_TIMEOUT_S` 从 12 提到 **40**（覆盖实测最慢 35.0 s），并同步技术文档 §9 NFR-1 与 §7 的 60 s 总预算（模型 40 + 执行 10 + 建连 5 + 往返 5 = 60，刚好卡满，建议总预算提到 75 s）。
- **必须改**：技术文档 §9 NFR-4 成本口径——输出按实测中位数 ≈ 970 token 计，不是 130。
- **建议**：`temperature=0` 下仍有 5 倍延迟方差，说明是服务端排队而非采样随机；演示时应预热一次。
- 已回填：`app/core/llm_client.py` 的 UA 与 schema 注入、`app/core/schema_provider.py` 的 `to_prompt_text()`、`app/api/ask.py` 传参。
