#!/usr/bin/env bash
# 建库并按顺序导入 server/sql/mysql 下的表结构和初始数据。
#
#   MYSQL_PASSWORD=你的口令 scripts/setup-db.sh
#
# 连接信息读环境变量，默认值与 application-local.yaml 相同：
#   MYSQL_HOST(127.0.0.1) MYSQL_PORT(3306) MYSQL_USERNAME(root) MYSQL_PASSWORD(123456) MYSQL_DATABASE(ruoyi-vue-pro)
# 库里已经有表时会停下来，不会覆盖；确认要重建时，请自己先删库。
set -euo pipefail

cd "$(dirname "$0")/../server/sql/mysql"
name="${MYSQL_DATABASE:-ruoyi-vue-pro}"
export MYSQL_PWD="${MYSQL_PASSWORD:-123456}"
client=(mysql -h "${MYSQL_HOST:-127.0.0.1}" -P "${MYSQL_PORT:-3306}" -u "${MYSQL_USERNAME:-root}" --default-character-set=utf8mb4)

command -v mysql >/dev/null || { echo '找不到 mysql 命令，请先安装 MySQL 客户端' >&2; exit 1; }
count=$("${client[@]}" -N -e "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = '$name'")
if [ "$count" != 0 ]; then
  echo "数据库 $name 里已有 $count 张表，没有做任何改动" >&2
  exit 1
fi

"${client[@]}" -e "CREATE DATABASE IF NOT EXISTS \`$name\` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
for file in ruoyi-vue-pro.sql quartz.sql modules/*.sql worktocompany.sql; do
  echo "导入 $file"
  "${client[@]}" "$name" < "$file"
done
"${client[@]}" -N -e "SELECT CONCAT('完成，共 ', COUNT(*), ' 张表') FROM information_schema.tables WHERE table_schema = '$name'"
