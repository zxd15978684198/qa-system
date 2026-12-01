#!/usr/bin/env bash
# 演示前预检：跑完这一条，全绿才开录。
# 用法：bash scripts/precheck.sh
set -u
fail=0
say() { printf '%-46s %s\n' "$1" "$2"; }
ok()  { say "$1" "OK"; }
bad() { say "$1" "FAIL"; fail=1; }

echo "=== 1. 容器 ==="
if docker ps --filter name=qa-mysql --filter status=running -q | grep -q .; then
  ok "qa-mysql 运行中"
else
  bad "qa-mysql 未运行 → docker compose up -d"
fi

echo "=== 2. 四表行数（期望 40/15/5760/2400）==="
rows=$(docker exec qa-mysql mysql -uroot -proot_pwd -Nse \
  "SELECT (SELECT COUNT(*) FROM askdata.doc), (SELECT COUNT(*) FROM askdata.app_user), \
          (SELECT COUNT(*) FROM askdata.search_log), (SELECT COUNT(*) FROM askdata.user_behavior)" 2>/dev/null)
if [ "$rows" = "40	15	5760	2400" ]; then ok "四表行数 $rows"; else bad "四表行数 $rows"; fi

echo "=== 3. 中文编码（期望 字节数 = 字数 × 3）==="
# 全中文标题在 utf8mb4 下 LENGTH = CHAR_LENGTH × 3；
# 若被按 cp1252 读入再写入，会变成「Ã¤Â¸Â­」这类双编码，比值不再是 3。
enc=$(docker exec qa-mysql mysql -uroot -proot_pwd -Nse \
  "SELECT CHAR_LENGTH(title), LENGTH(title) FROM askdata.doc ORDER BY id LIMIT 1" 2>/dev/null)
chars=$(printf '%s' "$enc" | cut -f1)
bytes=$(printf '%s' "$enc" | cut -f2)
if [ -n "$chars" ] && [ "$bytes" = "$((chars * 3))" ]; then
  ok "字数 $chars / 字节 $bytes（比值 3）"
else
  bad "字数 $chars / 字节 $bytes（期望 $((chars * 3))）→ 字符集坏了，重建容器"
fi

echo "=== 4. 数据窗口（期望 7 个日期点）==="
pts=$(docker exec qa-mysql mysql -uroot -proot_pwd -Nse \
  "SELECT COUNT(DISTINCT DATE(search_time)) FROM askdata.search_log \
   WHERE DATE(search_time) BETWEEN DATE_SUB(CURDATE(), INTERVAL 6 DAY) AND CURDATE()" 2>/dev/null)
if [ "$pts" = "7" ]; then ok "最近 7 天 = $pts 个日期点"; else bad "最近 7 天 = $pts 个日期点 → 重导：docker compose down -v && docker compose up -d"; fi

echo "=== 5. 后端健康 ==="
h=$(curl -s -m 5 http://127.0.0.1:8000/api/health 2>/dev/null)
case "$h" in *'"db":true'*'"model":true'*) ok "$h";; *) bad "health=$h → 起后端或填 key";; esac

echo "=== 6. 前端可达 ==="
code=$(curl -s -o /dev/null -w '%{http_code}' -m 5 http://localhost:5173/ 2>/dev/null)
if [ "$code" = "200" ]; then ok "localhost:5173 = 200"; else bad "localhost:5173 = $code → cd frontend && npm run dev"; fi

echo "=== 7. 三句端到端 ==="
check_ask() {
  local q="$1" want_rows="$2" want_chart="$3" label="$4"
  local body
  body=$(curl -s -m 90 -X POST http://127.0.0.1:8000/api/ask \
    -H 'Content-Type: application/json' -d "{\"question\":\"$q\"}")
  local got
  got=$(printf '%s' "$body" | python -c "
import sys,json
try:
    d=json.load(sys.stdin)
    print('%s|%s' % (d.get('row_count'), (d.get('chart') or {}).get('type')))
except Exception:
    print('ERR|ERR')
" 2>/dev/null)
  if [ "$got" = "$want_rows|$want_chart" ]; then ok "$label ($got)"; else bad "$label 期望 $want_rows|$want_chart 实得 $got"; fi
}
check_ask "2024 年下载量前 10 的文献" 7 bar "S1 2024 下载量前 10"
check_ask "最近 7 天每天的检索次数" 7 line "S2 最近 7 天检索次数"
check_ask "按学科统计文献数量和平均下载量" 8 bar "S3 按学科统计"

echo
if [ "$fail" -eq 0 ]; then echo "=== 全部通过，可以开录 ==="; else echo "=== 有 FAIL，先修再录 ==="; fi
exit "$fail"
