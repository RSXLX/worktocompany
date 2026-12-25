/// <reference types="vite/client" />

declare module '*.vue' {
  import { DefineComponent } from 'vue'
  const component: DefineComponent<{}, {}, any>
  export default component
}

interface ImportMetaEnv {
  readonly VITE_APP_TITLE: string
  // 产品副标题，显示在侧栏、登录页
  readonly VITE_APP_SUBTITLE?: string
  readonly VITE_PORT: number
  readonly VITE_OPEN: string
  readonly VITE_DEV: string
  readonly VITE_APP_CAPTCHA_ENABLE: string
  readonly VITE_APP_TENANT_ENABLE: string
  readonly VITE_APP_DEFAULT_LOGIN_TENANT: string
  readonly VITE_APP_DEFAULT_LOGIN_USERNAME: string
  readonly VITE_APP_DEFAULT_LOGIN_PASSWORD: string
  // 登录页显示的第三方登录，社交平台类型以逗号分隔（20 钉钉、30 企业微信），缺省不显示
  readonly VITE_APP_SOCIAL_LOGIN_TYPES?: string
  readonly VITE_BASE_URL: string
  readonly VITE_API_URL: string
  readonly VITE_BASE_PATH: string
  readonly VITE_DROP_DEBUGGER: string
  readonly VITE_DROP_CONSOLE: string
  readonly VITE_SOURCEMAP: string
  readonly VITE_OUT_DIR: string
  // 打包体积分析，仅 build 时为 'true' 才开启
  readonly VITE_USE_BUNDLE_ANALYZER?: string
  // CSS 分包开关，仅为 'false' 时合并为单个 CSS 文件，缺省时按 chunk 拆分
  readonly VITE_USE_CSS_SPLIT?: string
  // Element Plus 全量样式，仅为 'true' 时一次性引入全量样式并关闭按需样式，缺省按需引入
  readonly VITE_USE_ALL_ELEMENT_PLUS_STYLE?: string
  // CSS 产物目标，逗号分隔（如 chrome87,safari14），仅影响 CSS 转换/压缩；缺省使用 Vite 默认目标
  readonly VITE_CSS_TARGET?: string
  // dev 启动后复制服务地址到剪贴板，取值 local / network，缺省不复制
  readonly VITE_DEV_URL_COPY?: string
  readonly VITE_GOVIEW_URL: string
  // 是否隐藏全局设置（顶部齿轮及设置抽屉），仅为 'true' 时隐藏，缺省时显示
  readonly VITE_HIDE_GLOBAL_SETTING?: string
  // 文件预览 File Viewer 完整版静态资源目录（@file-viewer/web-full@3.3.3 的 dist 目录），缺省使用 jsDelivr 固定版本
  readonly VITE_FILE_VIEWER_ASSET_BASE_URL?: string
  // API 加解密相关配置
  readonly VITE_APP_API_ENCRYPT_ENABLE: string
  readonly VITE_APP_API_ENCRYPT_HEADER: string
  readonly VITE_APP_API_ENCRYPT_ALGORITHM: string
  readonly VITE_APP_API_ENCRYPT_REQUEST_KEY: string
  readonly VITE_APP_API_ENCRYPT_RESPONSE_KEY: string
  // AJ 报表 Excel、Word、PDF 报表组件（Univer）资源地址（静态服务器或 CDN）；.env 默认通用资源包的 CDN 地址，部署可用同名变量覆盖
  readonly VITE_AJREPORT_UNIVER_BASE_URL?: string
  // AJ 报表 PDF 浏览器生成用的中文字体：同域或允许跨域的 TrueType 地址，留空用默认字库；配置的字体失败或缺字时提示错误
  readonly VITE_AJREPORT_PDF_FONT_URL?: string
  // 打印模板（HiPrint）运行时目录（受信 HTTPS CDN、同源目录或内网静态服务，按 npm 包路径排列），设计器、预览与业务打印据此加载；没有默认值，留空时拒绝加载
  readonly VITE_AJREPORT_HIPRINT_BASE_URL?: string
}

// 应用图标子集（build/vite/appIcons.ts 生成）
declare module 'virtual:app-icons' {
  import type { IconifyJSON } from '@iconify/vue'
  export const collections: IconifyJSON[]
}

// Element Plus 全量样式（build/vite/elementPlusStyle.ts 生成），仅作副作用导入
declare module 'virtual:element-plus-style' {}

declare global {
  interface ImportMeta {
    readonly env: ImportMetaEnv
  }
}
