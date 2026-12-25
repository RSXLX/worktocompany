import type { Preset, UtilObject } from 'unocss'
import { FileSystemIconLoader } from '@iconify/utils/lib/loader/node-loaders'

// https://www.npmjs.com/package/@uni-helper/unocss-preset-uni
import { presetUni } from '@uni-helper/unocss-preset-uni'
// @see https://unocss.dev/presets/legacy-compat
import { presetLegacyCompat } from '@unocss/preset-legacy-compat'
import {
  defineConfig,
  presetIcons,
  transformerDirectives,
  transformerVariantGroup,
} from 'unocss'

/**
 * 旧颜色 => 设计变量。同一个颜色在文字、边框、底色里含义不同，所以按 CSS 属性分开。
 * 模板里的 text-[#333]、bg-white 等写法不用逐页修改，生成样式时统一替换。
 */
const G: Record<string, Record<string, string>> = {
  text: {
    '--app-text-color-primary': '333 222 111 000 1f1f1f 1f2937 323333 181818 111827 1f2329 262626 303133 374151 0f172a 1e293b',
    '--app-text-color-regular': '666 555 444 606266 475467 4e5969 334155 475569 4b5563 595959 777',
    '--app-text-color-secondary': '999 888 6b7280 9ca3af 8c8c8c 909399 94a3b8 667085 8c99a8 aaa 969799 64748b',
    '--app-text-color-placeholder': 'bbb',
    '--app-text-color-disabled': 'ccc ddd c8c9cc c0c4cc bfbfbf dcdcdc',
    '--app-link-color': '1677ff 1890ff 3370ff 409eff 3b82f6 4d80f0 0958d9 2f54eb 4380d9 2f7dff 2563eb 0957de 576b95',
  },
  border: {
    '--app-border-color': 'ddd ccc d1d5db dcdfe6 d9d9d9 e5e5e5 e5e7eb e5e6eb e4e7ed dcdee0 e8e8e8',
    '--app-link-tint': 'b3d8ff dbeafe d9ecff bae0ff 8cbcff',
    '--app-warning-tint': 'ffd591',
    '--app-border-color-lighter': 'f0f0f0 eee ebeef5 f5f5f5 ebebeb ebedf0 ededed eef0f3 f1f3f5 f2f3f5 f7f8fa',
  },
  bg: {
    '--app-page-color': 'f5f5f5 f0f2f5 f5f6f7 f4f5f7',
    '--app-solid-color': '1677ff 1890ff 3370ff 409eff 3b82f6 4d80f0 0958d9 2f54eb 4380d9 2f7dff 2563eb 0957de',
    '--app-danger-solid': 'f5222d ff4d4f f56c6c fa5151 ee0a24 fa4350 cf1322 ef4444',
    '--app-fill-color-lighter': 'f7f8fa f8f8f8 fafafa f7f7f7 f8fafc f7f8f9 f5f7fa f8f9fb f9f9f9 f5f6f8 f9fafb f3f4f6 f3f5f8 f3f6fb f3f5f7',
    '--app-fill-color': 'f2f3f5 f0f0f0 eee f1f5f9 eef2f7 edf0f5 e8edf5 e8eaed e6e6e6 d8d8d8 e5e7eb ededed ebebeb f1f3f6 e5e5e5',
    '--app-link-tint': 'e6f0ff f7faff f6f9ff eef6ff e6f4ff ecf5ff e8f3ff e6f7ff f0f7ff f0f5ff edf5ff e8f4ff eef4ff edf4ff',
    '--app-danger-tint': 'fff1f0 fff2f0 fef0f0 fff0f0',
    '--app-warning-tint': 'fff7e6 fffbe6 fdf6ec fffaf0 fff8e8 fff7ed',
    '--app-success-tint': 'f6ffed f0f9eb e8f7ec dff5d8 95ec69',
  },
  any: {
    '--app-solid-color': '1677ff 1890ff 3370ff 409eff 3b82f6 4d80f0 0958d9 2f54eb 4380d9 2563eb 3a84de 2f7df6',
    '--app-tone-4': '722ed1 9254de',
    '--app-color-danger': 'f5222d ff4d4f f56c6c fa5151 ee0a24 fa4350 cf1322 ef4444 dc2626 ff3000 fa3534 f04438 e64340 d93026',
    '--app-color-warning': 'fa8c16 faad14 e6a23c d48806 d46b08 fa541c ad6800 f59e0b f97316 ff9800 ff976a 8a5a00 f5b800 f0a020 f0ad4e f0a23a 8f5b00 8c6d1f ed7b2f',
    '--app-color-success': '52c41a 07c160 389e0d 22c55e 16a34a 13c2c2 67c23a 95d475 34a853 237a48 18a058 16733d',
  },
}
const rgb = (h: string) => (h.length === 3 ? Array.from(h).map(c => c + c) : h.match(/../g)!).map(x => Number.parseInt(x, 16)).join(',')
const MAP: Record<string, Record<string, string>> = Object.fromEntries(Object.entries(G).map(([k, v]) => [k, Object.fromEntries(Object.entries(v).flatMap(([t, hs]) => hs.split(' ').map(h => [rgb(h), t])))]))
const kind = (p: string) => p.startsWith('background') ? 'bg' : /^border|^outline|divide|ring/.test(p) ? 'border' : 'text'
const RGB = /rgba?\(\s*(\d+)[ ,]+(\d+)[ ,]+(\d+)\s*(?:[,/]\s*(var\([^()]*\)|[\d.]+%?)\s*)?\)/g

function tokenPostprocess(util: UtilObject) {
  for (const e of util.entries as [string, string | number | undefined][]) {
    if (typeof e[1] !== 'string') {
      continue
    }
    if (e[0] === 'background-color') {
      e[1] = e[1].replace('var(--app-link-color)', 'var(--app-solid-color)') // bg-primary 上面放白字
    }
    if (!/color|background|fill|stroke/.test(e[0])) {
      continue // 阴影等保持原样
    }
    e[1] = e[1].replace(RGB, (m, r, g, b, a) => {
      const key = `${r},${g},${b}`
      const fixed = a && /^[\d.]/.test(a) // 真正的半透明，如 bg-white/20
      if (key === '255,255,255') return !fixed && e[0] === 'background-color' ? 'var(--app-surface-color)' : m
      const token = MAP[kind(String(e[0]))][key] || MAP.any[key]
      if (!token) return m
      return fixed ? `color-mix(in srgb, var(${token}) ${Math.round(Number.parseFloat(a) * 100)}%, transparent)` : `var(${token})`
    })
  }
  // 项目没有引入样式重置，只写宽度的边框默认是 none，看不到线
  for (const [p] of [...util.entries]) {
    const m = /^border(-top|-right|-bottom|-left)?-width$/.exec(p)
    if (!m) continue
    const side = `border${m[1] || ''}`
    util.entries.push([`${side}-style`, 'solid'], [`${side}-color`, 'var(--app-border-color-light)'])
  }
}

export default defineConfig({
  presets: [
    presetUni({
      attributify: false,
    }),
    presetIcons({
      scale: 1.2,
      warn: true,
      extraProperties: {
        'display': 'inline-block',
        'vertical-align': 'middle',
      },
      collections: {
        // 注册本地 SVG 图标集合, 从本地文件系统加载图标
        // 在 './src/static/my-icons' 目录下的所有 svg 文件将被注册为图标，
        // my-icons 是图标集合名称，使用 `i-my-icons-图标名` 调用
        'my-icons': FileSystemIconLoader(
          './src/static/my-icons',
          // 可选的，你可以提供一个 transform 回调来更改每个图标
          (svg) => {
            let svgStr = svg

            // 如果 SVG 文件未定义 `fill` 属性，则默认填充 `currentColor`, 这样图标颜色会继承文本颜色，方便在不同场景下适配
            svgStr = svgStr.includes('fill="') ? svgStr : svgStr.replace(/^<svg /, '<svg fill="currentColor" ')

            // 如果 svg 有 width, 和 height 属性，将这些属性改为 1em，否则无法显示图标
            svgStr = svgStr.replace(/(<svg.*?width=)"(.*?)"/, '$1"1em"').replace(/(<svg.*?height=)"(.*?)"/, '$1"1em"')

            return svgStr
          },
        ),
      },
    }),
    // TODO: check 是否会有别的影响
    // 处理低端安卓机的样式问题
    // 将颜色函数 (rgb()和hsl()) 从空格分隔转换为逗号分隔，更好的兼容性app端，example：
    // `rgb(255 0 0)` -> `rgb(255, 0, 0)`
    // `rgba(255 0 0 / 0.5)` -> `rgba(255, 0, 0, 0.5)`
    presetLegacyCompat({
      commaStyleColorFunction: true,
      legacyColorSpace: true, // by QQ4群-量子蔷薇
      // @菲鸽 unocss 配置中，建议在 presetLegacyCompat 中添加 legacyColorSpace: true，以去除生成的颜色样式中的 in oklch 关键字，现在发现有些渐变色生成不符合预期
    }) as Preset,
  ],
  transformers: [
    // 启用指令功能：主要用于支持 @apply、@screen 和 theme() 等 CSS 指令
    transformerDirectives(),
    // 启用 () 分组功能
    // 支持css class组合，eg: `<div class="hover:(bg-gray-400 font-medium) font-(light mono)">测试 unocss</div>`
    transformerVariantGroup(),
  ],
  shortcuts: [
    {
      center: 'flex justify-center items-center',
    },
  ],
  // 动态图标需要在这里配置，或者写在vue页面中注释掉
  safelist: ['i-carbon-code', 'i-carbon-home', 'i-carbon-user', 'i-carbon-document', 'i-carbon-chat', 'i-carbon-user-avatar'],
  rules: [
    [
      'p-safe',
      {
        padding:
          'env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left)',
      },
    ],
    [/^rounded-(?:12|16)rpx$/, () => ({ 'border-radius': 'var(--app-card-radius)' })],
    ['pt-safe', { 'padding-top': 'env(safe-area-inset-top)' }],
    ['pb-safe', { 'padding-bottom': 'env(safe-area-inset-bottom)' }],
  ],
  postprocess: [tokenPostprocess],
  theme: {
    colors: {
      /** 主题色，用法如: text-primary */
      primary: 'var(--app-link-color)',
    },
    boxShadow: {
      sm: 'var(--app-ring)',
    },
    fontSize: {
      /** 提供更小号的字体，用法如：text-2xs */
      '2xs': ['20rpx', '28rpx'],
      '3xs': ['18rpx', '26rpx'],
    },
  },
  // windows 系统会报错：[plugin:unocss:transformers:pre] Cannot overwrite a zero-length range - use append Left or prependRight instead.
  // 去掉下面的就正常了
  // content: {
  //   /**
  //    * 解决小程序报错 `./app.wxss(78:2814): unexpected unexpected at pos 5198`
  //    * 为什么同时使用include和exclude？虽然看起来多余，但同时配置两者是一种常见的 `防御性编程` 做法。
  //      1. 结构变化保障 : 如果未来项目结构发生变化，某些排除目录可能被移动到包含路径下，exclude配置可以确保它们仍被排除
  //      2. 明确性 : 明确列出要排除的目录使配置意图更加清晰
  //      3. 性能优化 : 避免处理不必要的文件，提高构建性能
  //      4. 防止冲突 : 排除第三方库和构建输出目录，避免潜在的CSS冲突
  //    */
  //   pipeline: {
  //     exclude: [
  //       'node_modules/**/*',
  //       'public/**/*',
  //       'dist/**/*',
  //     ],
  //     include: [
  //       './src/**/*',
  //     ],
  //   },
  // },
})
