<p align="center"><img src="web/public/logo.svg" width="72" alt="" /></p>
<h1 align="center">WorkToCompany</h1>
<p align="center">企业协同办公：签到、请假、审批、任务、项目、人事、财务，一套系统，网页和手机都能用。</p>

![工作台，深色](docs/images/home-dark.png)

WorkToCompany 基于开源项目[芋道 ruoyi-vue-pro](https://github.com/YunaiV/ruoyi-vue-pro) 二次开发。后端能力主要来自芋道，本仓库重做了网页端和移动端的整套界面，补了一批演示数据脚本，并清理了默认配置。适合想先在本机跑起来看看、再按自己公司改的团队。

## 界面

默认是黑色浮岛外观，也可以换成浅色或跟随系统。顶栏的浮岛显示当前要处理的事（待审批、逾期任务、今天的日程、打卡），点开就能办。

| 深色 | 浅色 |
|---|---|
| ![待办审批](docs/images/todo-dark.png) | ![工作台](docs/images/home-light.png) |
| ![客户管理](docs/images/crm-dark.png) | ![项目看板](docs/images/project-light.png) |

移动端：

![移动端](docs/images/mobile.png)

改造前后对比：

![改造前后](docs/images/before-after.png)

设计变量、组件和写页面的规则见 [docs/design.md](docs/design.md)。

## 功能

| 模块 | 内容 |
|---|---|
| 日常办公 | 签到打卡、请假、加班、出差、报销、公告、日程、任务、工作汇报、会议室、用车、印章、办公用品、公文、企业网盘 |
| 审批流程 | 流程设计器（两种）、表单设计器、会签或签、转办、加签、超时处理 |
| 项目管理 | 项目、迭代、工作项、看板、知识库 |
| 人力资源 | 员工档案、招聘、排班考勤、薪资、社保、绩效、员工自助 |
| 财务管理 | 账套、凭证、账簿、结账、资产负债表和利润表 |
| 业务 | 客户管理、进销存、仓储、生产制造、商城、会员、支付、物联网 |
| 沟通与工具 | 即时通讯、报表和大屏设计、AI 助手 |
| 系统 | 账号、角色权限、部门岗位、多租户、日志、文件、定时任务、代码生成 |

## 本机启动

需要先装好：

- JDK 17 或 21、Maven 3.9
- MySQL 8、Redis 6 以上
- Node 22.22.1 以上（或 24.11 以上）、pnpm 10

**1. 建库**

```bash
MYSQL_PASSWORD=你的口令 scripts/setup-db.sh
```

脚本会新建 `ruoyi-vue-pro` 库并按顺序导入 `server/sql/mysql/` 下的文件。库里已经有表时会停下来，不会覆盖。

**2. 启动后端**

```bash
cd server
mvn -T 1C -Dmaven.test.skip=true package
MYSQL_PASSWORD=你的口令 java -jar yudao-server/target/yudao-server.jar --spring.profiles.active=local
```

后端在 48080 端口。数据库和 Redis 的地址都可以用环境变量改，见[配置](#配置)。

**3. 启动网页端**

```bash
cd web
pnpm install
pnpm dev
```

打开 <http://localhost:5173>，用 `admin` / `admin123` 登录。**放到公网前一定要先改掉这个密码。**

**4. 启动移动端（可选）**

```bash
cd mobile
pnpm install
pnpm dev:h5
```

打开 <http://localhost:9000>。第一次启动会生成 `src/pages.json`，如果页面空白，停掉再启动一次。小程序和 App 的打包方法见 [mobile/README.md](mobile/README.md)。

### 导入演示数据（可选）

空库登录后大多数页面没有内容。下面的脚本会造一家 27 人的示例公司，并走真实接口发起审批、打卡、记账。人名、公司和数据都是虚构的，请只在空库上使用：重跑时它会先清掉业务表里的旧数据再写。全程大约 10 分钟。

```bash
MYSQL_PASSWORD=你的口令 python3 scripts/seed/run.py
```

只需要 Python 3.9 以上和 `mysql` 命令行。每个演示账号的初始口令都和 `admin` 相同，账号名见 `scripts/seed/01_org.py`。

## 配置

| 变量 | 用途 | 默认值 |
|---|---|---|
| `MYSQL_HOST` `MYSQL_PORT` `MYSQL_DATABASE` `MYSQL_USERNAME` `MYSQL_PASSWORD` | 数据库 | `127.0.0.1` `3306` `ruoyi-vue-pro` `root` `123456` |
| `REDIS_HOST` `REDIS_PORT` | Redis | `127.0.0.1` `6379` |
| `SERVER_PORT` | 后端端口。改了之后，「基础设施 → 文件配置」里数据库存储的域名也要改成新端口 | `48080` |
| `MYBATIS_ENCRYPTOR_PASSWORD` | 数据库敏感字段的加密密钥，16 位 | 占位值 |
| `ADMIN_UI_URL` | 消息里跳转链接用的网页地址 | `http://127.0.0.1:5173` |
| `QUESTDB_HOST` `QUESTDB_PORT` | 物联网模块存设备消息，不用该模块可以不装 | `127.0.0.1` `8812` |

微信、钉钉、企业微信、支付、短信、地图和 AI 服务都没有内置密钥，要用时在 `server/yudao-server/src/main/resources/application-*.yaml` 和后台的对应页面填自己的。

### 上线前要改的

- `admin` 的密码；如果导入过演示数据，也要停用演示账号
- `MYBATIS_ENCRYPTOR_PASSWORD`：要在写入正式数据之前换，之后再换会解不开旧数据
- 接口加密密钥：`web/.env`、`mobile/env/.env`、`application.yaml` 三处要一致
- 用 `dev` 或自建的配置文件启动，不要用 `local`：它打开了免登录的调试令牌，并关掉了验证码
- `web/.env.prod` 里的 `VITE_BASE_URL`，然后执行 `pnpm build:prod`

## 目录

```text
server/   后端，Java 17 + Spring Boot 3.5 + MyBatis-Plus + Flowable
web/      网页端，Vue 3 + Vite + Element Plus + UnoCSS
mobile/   移动端，uni-app + Vue 3 + Wot UI，可发 H5、小程序、App
scripts/  建库脚本、演示数据脚本
docs/     设计说明和截图
```

## 和上游的不同

- 网页端和移动端换成新的外观、导航和工作台，页面里的写死颜色统一成设计变量
- 移动端补上了各类办公申请的审批详情
- 打卡规则：下班后仍可打卡，算正常；上游在下班时间之后不能打卡
- `scripts/db/generate_schema.py`：从实体类生成各业务模块的 MySQL 表结构，生成结果在 `server/sql/mysql/modules/`
- 去掉统计脚本、文档横幅和推广入口，默认配置里不再带任何第三方密钥
- 只保留 MySQL 的初始化脚本，移除了没有对应代码的菜单

当前对应的上游版本：

| 目录 | 上游仓库 | 提交 |
|---|---|---|
| `server/` | [YunaiV/ruoyi-vue-pro](https://github.com/YunaiV/ruoyi-vue-pro) `master-jdk17` | `7f58e0d` |
| `web/` | [yudaocode/yudao-ui-admin-vue3](https://github.com/yudaocode/yudao-ui-admin-vue3) `master` | `19eb94d` |
| `mobile/` | [yudaocode/yudao-ui-admin-uniapp](https://github.com/yudaocode/yudao-ui-admin-uniapp) `master` | `aaf212b` |

Java 包名、配置前缀 `yudao.*` 和模块名沿用上游，方便以后合并更新。

## 许可

[MIT](LICENSE)。上游的版权声明，以及用了其他许可的文件，列在 [NOTICE](NOTICE.md)。感谢芋道、vue-element-plus-admin 和 unibest 的作者。
