import { defineConfig, presetUno } from 'unocss'
import transformerVariantGroup from '@unocss/transformer-variant-group'

/**
 * 原子类的调色板接到设计变量（src/styles/var.css），text-gray-500、bg-red-50 这类写法会随明暗切换。
 * 新写的页面优先直接用变量，如 text-[var(--el-text-color-secondary)]
 */
type Scale = Record<string, string>

/** 补上 1 ~ 9 的简写（text-gray-5 等同 text-gray-500） */
function withShortcuts(scale: Scale): Scale {
  const result: Scale = { ...scale }
  for (const [key, value] of Object.entries(scale)) {
    if (/^[1-9]00$/.test(key)) {
      result[key[0]] = value
    }
  }
  return result
}

const gray = withShortcuts({
  DEFAULT: 'var(--el-text-color-placeholder)',
  50: 'var(--el-fill-color-lighter)',
  100: 'var(--el-fill-color)',
  200: 'var(--el-border-color-light)',
  300: 'var(--el-border-color)',
  400: 'var(--el-text-color-placeholder)',
  500: 'var(--el-text-color-secondary)',
  600: 'var(--el-text-color-regular)',
  700: 'var(--el-text-color-regular)',
  800: 'var(--el-text-color-primary)',
  900: 'var(--el-text-color-primary)',
  950: 'var(--el-text-color-primary)'
})

/** 状态色：成功、警告、危险 */
const status = (name: 'success' | 'warning' | 'danger') =>
  withShortcuts({
    DEFAULT: `var(--el-color-${name})`,
    50: `var(--app-${name}-tint)`,
    100: `var(--app-${name}-tint)`,
    200: `var(--el-color-${name}-light-7)`,
    300: `var(--el-color-${name}-light-5)`,
    400: `var(--el-color-${name}-light-3)`,
    500: `var(--el-color-${name})`,
    600: `var(--el-color-${name})`,
    700: `var(--el-color-${name})`,
    800: `var(--el-color-${name}-dark-2)`,
    900: `var(--el-color-${name}-dark-2)`
  })

/** 其它色相：取一个变量，浅阶与卡片底色混合 */
const hue = (color: string) => {
  const mix = (percent: number) =>
    `color-mix(in srgb, var(${color}) ${percent}%, var(--app-surface-color))`
  return withShortcuts({
    DEFAULT: `var(${color})`,
    50: mix(8),
    100: mix(14),
    200: mix(28),
    300: mix(46),
    400: mix(78),
    500: `var(${color})`,
    600: `var(${color})`,
    700: `var(${color})`,
    800: `var(${color})`,
    900: `var(${color})`
  })
}

const danger = status('danger')
const warning = status('warning')
const success = status('success')
const blue = hue('--app-blue-color')
const teal = hue('--app-chart-3')
const violet = hue('--app-chart-4')
const plum = hue('--app-chart-6')

export default defineConfig({
  presets: [presetUno({ dark: 'class', attributify: false })],
  // 变体分组：展开 hover:(a b)、lt-xl:(a b) 等写法，如 login/index.vue、MessageFiles.vue 中的分组类
  transformers: [transformerVariantGroup()],
  theme: {
    colors: {
      primary: 'var(--el-color-primary)',
      success,
      warning,
      danger,
      gray,
      slate: gray,
      zinc: gray,
      neutral: gray,
      stone: gray,
      red: danger,
      orange: warning,
      amber: warning,
      yellow: warning,
      green: success,
      emerald: success,
      lime: success,
      blue,
      sky: blue,
      indigo: blue,
      teal,
      cyan: teal,
      violet,
      purple: violet,
      fuchsia: plum,
      pink: plum,
      rose: plum
    }
  },
  shortcuts: {
    'wh-full': 'w-full h-full'
  },
  // 额外扫描 .ts 文件中的原子类
  content: {
    pipeline: {
      include: [/\.(vue|svelte|[jt]sx|mdx?|astro|elm|php|phtml|html|ts)($|\?)/]
    }
  }
})
