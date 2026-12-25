# 移动端

uni-app、Vue 3、Wot UI、UnoCSS、TypeScript。在 [yudao-ui-admin-uniapp](https://github.com/yudaocode/yudao-ui-admin-uniapp)（源自 [unibest](https://github.com/feige996/unibest)）上修改。

需要 Node 20 以上和 pnpm 9 以上。先启动后端，见仓库根目录的 [README](../README.md#本机启动)。

| 命令 | 用途 |
|---|---|
| `pnpm install` | 安装依赖 |
| `pnpm dev:h5` | 浏览器开发，<http://localhost:9000> |
| `pnpm build:h5` | 打包 H5 到 `dist/build/h5`，需要约 8 GB 内存 |
| `pnpm dev:mp-weixin` | 微信小程序，产物用微信开发者工具打开 |
| `pnpm build:app` | App 资源，再用 HBuilderX 打包 |

`src/pages.json` 和 `src/manifest.json` 是生成的，不提交。第一次启动时如果页面空白，停掉再启动一次。

## 配置

都在 `env/` 目录：

- `VITE_SERVER_BASEURL`：后端地址。用手机调试时要写电脑的局域网地址，不能写 `localhost`
- `VITE_WX_APPID`、`VITE_UNI_APPID`：小程序和 uni-app 的应用标识，填自己的

外观变量在 `src/style/tokens.scss`，和网页端用同一套值。只在 H5 上完整检查过界面，小程序和 App 没有逐页验证。
