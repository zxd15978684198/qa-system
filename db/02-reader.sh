#!/bin/bash
# 建立只读账号 reader（应用运行时唯一使用的账号，AGENTS.md R-3）。
#
# 为什么单独一个脚本、而不是写进 db/init.sql：
#   db/init.sql 是冻结的（AGENTS.md R-4），行数与验收数字以它为准，且有 init.sha256 校验。
#   这个账号与业务数据无关，属于「环境准备」，改它不该动冻结文件。
#
# 为什么是 .sh 而不是 .sql：
#   docker-entrypoint-initdb.d 按扩展名分派——.sql 交给 mysql 客户端（不做变量替换），
#   .sh 交给 bash（能读环境变量）。密码要从 .env 注入，不能硬编码进版本库。
#
# 执行时机：容器首次初始化、01-init.sql 之后。docker compose down 再 up 会重走一遍，
# 所以用 IF NOT EXISTS，可重复执行。
#
# 注意：MySQL 官方镜像对没有执行位的 .sh 是 `source`（而不是 `$f`），
# 所以这里不写 set -euo pipefail（会污染 entrypoint 的 shell），改用显式检查 + exit。

fail() {
  echo "[02-reader] 失败：$*" >&2
  exit 1
}

[ -n "${READER_USER:-}" ]     || fail "READER_USER 未传（见 compose.yaml）"
[ -n "${READER_PASSWORD:-}" ] || fail "READER_PASSWORD 未传（见 compose.yaml）"
[ -n "${MYSQL_DATABASE:-}" ]  || fail "MYSQL_DATABASE 未传（见 compose.yaml）"

mysql_exec() {
  mysql --protocol=socket -uroot -hlocalhost -p"${MYSQL_ROOT_PASSWORD}" "$@"
}

mysql_exec <<SQL
CREATE USER IF NOT EXISTS '${READER_USER}'@'%' IDENTIFIED BY '${READER_PASSWORD}';
GRANT SELECT ON \`${MYSQL_DATABASE}\`.* TO '${READER_USER}'@'%';
FLUSH PRIVILEGES;
SQL

# 自检：确认只读账号真的只有 SELECT。不通过就让容器初始化失败，而不是带病启动。
GRANTS="$(mysql_exec -Nse "SHOW GRANTS FOR '${READER_USER}'@'%'")"
[ -n "${GRANTS}" ] || fail "读不到 ${READER_USER} 的授权，账号可能没建成功"

if echo "${GRANTS}" | grep -qE '\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|ALL PRIVILEGES)\b'; then
  fail "${READER_USER} 拿到了 SELECT 以外的权限：${GRANTS}"
fi

echo "[02-reader] ${READER_USER}@% 已就绪，仅 SELECT"
