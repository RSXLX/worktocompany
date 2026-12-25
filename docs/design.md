# 界面设计说明

两套外观共用一套变量名，定义在 [`web/src/styles/var.css`](../web/src/styles/var.css)，移动端的同名变量在 [`mobile/src/style/tokens.scss`](../mobile/src/style/tokens.scss)。

- **深色（默认）**：近黑的底，内容像浮在上面的黑色岛屿。细边框分层，主按钮是白色，淡紫、天蓝、桃色和薄荷只做点缀。
- **浅色**：冷灰白的底，白卡片，靛蓝主色。

## 参考

版式参考了 [designeer.xyz](https://designeer.xyz) 收录的几个 SaaS 和办公类设计，主要是 [Dashboardblocks](https://www.dashboardblocks.com/templates) 的办公模板，也看了 SaaSFrame、Linear 和 BoardUI。沿用的是这些做法：

- 内容放在一块内嵌的面板里，侧栏直接落在窗口底色上
- 侧栏分组，顶部有带快捷键的搜索，底部是当前账号
- 一条统计用细线分成几格，数字大、说明小
- 下划线标签页、分段切换、周历和线性图标

只参考版式规则，没有使用它们的代码和素材。

## 规则

1. 页面里不写死颜色，用 `--app-*` 或 Element Plus 的 `--el-*` 变量。
2. 层次靠底色和 1px 细边，不加重阴影。
3. 颜色有固定含义：桃色是等你处理，蓝色是进行中，薄荷是完成，黄色是提醒，红色是逾期或危险操作。装饰用 `tone`，不用状态色。
4. 一个区域只放一个主按钮，其他按钮用默认样式。
5. 数字用等宽数字，表格里的状态用 `DictTag` 或 `AppTag`。
6. 打印件、公文、报表和手机预览固定为浅色，外层加 `app-force-light`。

## 主要变量

| 变量 | 深色 | 浅色 | 用途 |
|---|---|---|---|
| `--app-canvas-color` | `#050506` | `#eff1f6` | 窗口底、侧栏 |
| `--app-panel-color` | `#0b0b0d` | `#fafbfc` | 内容面板 |
| `--app-surface-color` | `#17171b` | `#ffffff` | 卡片、输入框 |
| `--el-color-primary` | `#ffffff` | `#4456d9` | 主按钮；上面的文字用 `--app-on-primary` |
| `--app-link-color` | `#babaff` | `#4456d9` | 链接、文字按钮 |
| `--app-selected-color` | `#282839` | `#eff1ff` | 选中的行、标签 |
| `--app-accent-color` | `#ffb87d` | `#a8531b` | 计数、等你处理 |
| `--app-blue-color` | `#70c2ff` | `#2f68b8` | 进行中 |

圆角从小到大是 5、7、9、14、20 像素：标签 5，按钮和输入框 9，卡片 14，面板和浮岛 20。
`--el-color-*` 要写六位十六进制，程序会解析它来计算主题色。

## 图表

分类色固定为 `--app-chart-1` 到 `--app-chart-6`，顺序不变，超过六类时其余合并为「其他」。两套颜色都做过色盲区分检查。

- 一张图只有一条数值轴，单位不同就拆开；写了两条数值轴的配置会由 `Echart` 自动拆成上下两格。
- 两个以上系列要有图例，文字用文字色，不用系列色。
- 在组件里用 `useChartTokens()` 取色，切换外观时会自动更新。

## 常用组件

都在 `web/src/components`，按文件名自动注册，不需要引入。

| 组件 | 用途 |
|---|---|
| `NowRow` | 浮岛和首页「此刻」的一行：图标、标题、说明、右侧状态 |
| `AppTag` | 带色点的状态标签 |
| `IconTile` | 圆角方块图标 |
| `StatGroup`、`StatItem` | 一组并排的数字 |
| `UserAvatar` | 头像；没有图片时显示名字，颜色由名字决定 |
| `EmptyState` | 空状态，说明原因并给出下一步 |
| `Echart` | 图表，自动套用上面的颜色 |

## 外壳

- `layout/components/island`：顶栏的浮岛，数据来自 `use-now.ts`
- `config/navigation.ts`：侧栏的分组和常用入口
- `config/quick-start.ts`：工作台「发起申请」的入口
- `config/page-header.ts`：哪些页面不显示页头

容器和卡片不要加 `transform`、`filter`、`backdrop-filter` 或 `contain`，否则里面的弹窗会以它为基准定位，显示错位。
