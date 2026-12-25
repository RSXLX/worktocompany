#!/bin/bash
# MySQL 容器首次启动时执行：按顺序导入表结构和初始数据，顺序与 scripts/setup-db.sh 相同
set -e
cd /sql
for file in ruoyi-vue-pro.sql quartz.sql modules/*.sql worktocompany.sql; do
  echo "导入 $file"
  MYSQL_PWD="$MYSQL_ROOT_PASSWORD" mysql --protocol=socket -uroot --default-character-set=utf8mb4 "$MYSQL_DATABASE" < "$file"
done
