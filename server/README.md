# 后端

Java 17、Spring Boot 3.5、MyBatis-Plus、Redis、Flowable。在[芋道 ruoyi-vue-pro](https://github.com/YunaiV/ruoyi-vue-pro) 上修改，包名和配置前缀沿用上游。

启动步骤见仓库根目录的 [README](../README.md#本机启动)，Docker 部署见 [script/docker-compose](script/docker-compose/README.md)。

## 结构

| 目录 | 内容 |
|---|---|
| `yudao-server` | 启动类和配置文件 |
| `yudao-dependencies` | 依赖版本 |
| `yudao-framework` | 公共组件：权限、多租户、缓存、消息、文件导入导出等 |
| `yudao-module-system` `yudao-module-infra` | 账号权限、日志、文件、定时任务、代码生成 |
| `yudao-module-oa` `yudao-module-bpm` `yudao-module-pms` `yudao-module-im` | 日常办公、审批流程、项目、即时通讯 |
| `yudao-module-hrm` `yudao-module-fms` | 人力资源、财务 |
| `yudao-module-crm` `yudao-module-erp` `yudao-module-wms` `yudao-module-mes` | 客户、进销存、仓储、生产 |
| `yudao-module-mall` `yudao-module-member` `yudao-module-pay` `yudao-module-mp` | 商城、会员、支付、公众号 |
| `yudao-module-ai-*` `yudao-module-iot` `yudao-module-report` | AI、物联网、报表 |
| `sql/mysql` | 表结构和初始数据，用 `scripts/setup-db.sh` 导入 |

不用的模块可以在 `yudao-server/pom.xml` 里去掉依赖，再停用对应菜单。

## 常用命令

```bash
mvn -T 1C -Dmaven.test.skip=true package
```

```bash
mvn -pl yudao-module-oa -am test
```

接口文档：启动后打开 <http://127.0.0.1:48080/doc.html>。

## 表结构

`sql/mysql/ruoyi-vue-pro.sql` 是系统、基础设施等表。各业务模块的表在 `sql/mysql/modules/`，由 `scripts/db/generate_schema.py` 从实体类生成；改了实体类后重新运行它，并自己给线上库写升级语句。Flowable 的表在第一次启动时自动创建。
