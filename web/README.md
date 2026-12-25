# 网页端

Vue 3、Vite、Element Plus、UnoCSS、TypeScript。在 [yudao-ui-admin-vue3](https://github.com/yudaocode/yudao-ui-admin-vue3)（源自 [vue-element-plus-admin](https://github.com/kailong321200875/vue-element-plus-admin)）上修改。

需要 Node 22.22.1 以上（或 24.11 以上）和 pnpm 10。先启动后端，见仓库根目录的 [README](../README.md#本机启动)。

| 命令 | 用途 |
|---|---|
| `pnpm install` | 安装依赖 |
| `pnpm dev` | 开发，<http://localhost:5173> |
| `pnpm build:prod` | 打包到 `dist-prod`，先改 `.env.prod` 的 `VITE_BASE_URL` |
| `pnpm ts:check` | 类型检查。项目很大，内存不够时把脚本里的 8192 调到 14000 |
| `pnpm lint` | ESLint、Stylelint、Prettier |

颜色、圆角、组件和写页面的规则见 [docs/design.md](../docs/design.md)。
