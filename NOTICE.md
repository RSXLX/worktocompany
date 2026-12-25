# 第三方来源与许可

WorkToCompany 是在下列项目上修改而成的，它们的许可文本原样保留在各目录里。

| 目录 | 项目 | 版权 | 许可 |
|---|---|---|---|
| `server/` | [ruoyi-vue-pro](https://github.com/YunaiV/ruoyi-vue-pro) | Copyright (c) 2021 ruoyi-vue-pro | MIT，见 `server/LICENSE` |
| `web/` | [yudao-ui-admin-vue3](https://github.com/yudaocode/yudao-ui-admin-vue3)，源自 [vue-element-plus-admin](https://github.com/kailong321200875/vue-element-plus-admin) | Copyright (c) 2021-present Archer | MIT，见 `web/LICENSE` |
| `mobile/` | [yudao-ui-admin-uniapp](https://github.com/yudaocode/yudao-ui-admin-uniapp)，源自 [unibest](https://github.com/feige996/unibest) | Copyright (c) 2025 菲鸽 | MIT，见 `mobile/LICENSE` |

仓库里还有一些文件使用其他许可：

| 位置 | 来源 | 许可 |
|---|---|---|
| `server/**/AuthRequestFactory.java` | justauth-spring-boot-starter | LGPL 3.0（见文件头） |
| `server/**/InvocableHandlerMethod.java`、AI 模块的 `siliconflow` 包 | Spring、Spring AI | Apache 2.0（见文件头） |
| `server/yudao-module-report`、`web/src/views/report/ajreport` | 移植自 [AJ-Report](https://gitee.com/anji-plus/report) | 以该项目的许可为准 |
| `web/public/tinymce` | TinyMCE 社区版 | GPL 2.0 或更高版本（页面声明 `license-key="gpl"`） |
| `mobile/src/pages-statistics/components/lime-echart/static/echarts.min.js` | Apache ECharts | Apache 2.0 |
| 界面图标 | [Lucide](https://lucide.dev) 等，经 Iconify 引用 | Lucide 为 ISC，其他图标集各自的许可 |

流程设计器使用 bpmn-js，它的许可要求保留画布右下角的 bpmn.io 标志，请不要移除或遮挡。
其余依赖的许可以 `pom.xml`、`package.json` 中各包自己的声明为准。
