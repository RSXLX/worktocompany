import type { AppTheme } from '@/store/theme'

/**
 * 图表画在 canvas 上，不能直接用 CSS 变量，这里保留一份同名同值的表。
 * 修改 src/style/tokens.scss 里的颜色时要一起改。
 */
const CHART_TOKENS: Record<AppTheme, Record<string, string>> = {
  dark: {
    '--app-text-color-primary': '#f5f5f7',
    '--app-text-color-regular': '#cbcbd2',
    '--app-text-color-secondary': '#9b9ba5',
    '--app-text-color-placeholder': '#777781',
    '--app-text-color-disabled': '#5a5a63',
    '--app-border-color': '#323238',
    '--app-border-color-light': '#29292e',
    '--app-border-color-lighter': '#212125',
    '--app-surface-color': '#17171b',
    '--app-fill-color': '#232328',
    '--app-fill-color-light': '#1c1c20',
    '--app-solid-color': '#5a68df',
    '--app-link-color': '#babaff',
    '--app-color-success': '#66d9c2',
    '--app-color-warning': '#ffbd6b',
    '--app-color-danger': '#ff8f86',
    '--app-danger-solid': '#c4473c',
    '--app-chart-1': '#6f7df0',
    '--app-chart-2': '#cf7440',
    '--app-chart-3': '#2f9f8a',
    '--app-chart-4': '#a077d8',
    '--app-chart-5': '#b0882c',
    '--app-chart-6': '#c9628d',
  },
  light: {
    '--app-text-color-primary': '#1b2230',
    '--app-text-color-regular': '#46536a',
    '--app-text-color-secondary': '#636f84',
    '--app-text-color-placeholder': '#7d889c',
    '--app-text-color-disabled': '#aeb6c4',
    '--app-border-color': '#dce1ea',
    '--app-border-color-light': '#e3e7ee',
    '--app-border-color-lighter': '#eaedf3',
    '--app-surface-color': '#ffffff',
    '--app-fill-color': '#edf0f5',
    '--app-fill-color-light': '#f3f5f9',
    '--app-solid-color': '#4456d9',
    '--app-link-color': '#4456d9',
    '--app-color-success': '#127565',
    '--app-color-warning': '#96600a',
    '--app-color-danger': '#b74337',
    '--app-danger-solid': '#c4473c',
    '--app-chart-1': '#4456d9',
    '--app-chart-2': '#c2622d',
    '--app-chart-3': '#0a8f72',
    '--app-chart-4': '#8452bf',
    '--app-chart-5': '#a8790f',
    '--app-chart-6': '#b0476f',
  },
}

const VAR_REG = /^var\((--app-[\w-]+)\)$/

/** 把配置里的 var(--app-*) 换成当前外观的颜色值，函数与其它值保持不变 */
function resolveColors(value: any, tokens: Record<string, string>): any {
  if (typeof value === 'string') {
    const match = VAR_REG.exec(value)
    return match ? tokens[match[1]] || value : value
  }
  if (Array.isArray(value)) {
    return value.map(item => resolveColors(item, tokens))
  }
  if (value && Object.getPrototypeOf(value) === Object.prototype) {
    return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, resolveColors(item, tokens)]))
  }
  return value
}

/** 坐标轴缺省样式：没有轴线，网格线很浅 */
function withAxisDefaults(axis: any): any {
  if (!axis) {
    return axis
  }
  if (Array.isArray(axis)) {
    return axis.map(withAxisDefaults)
  }
  return {
    ...axis,
    axisLine: { lineStyle: { color: 'var(--app-border-color)' }, ...axis.axisLine },
    axisLabel: { color: 'var(--app-text-color-secondary)', ...axis.axisLabel },
    splitLine: { lineStyle: { color: 'var(--app-border-color-lighter)' }, ...axis.splitLine },
  }
}

/** 饼图、漏斗图的标签不描边，用普通文字色 */
function withLabelDefaults(series: any): any {
  if (!Array.isArray(series)) {
    return series
  }
  return series.map(item => item.type === 'pie'
    ? { ...item, label: { color: 'var(--app-text-color-regular)', textBorderWidth: 0, ...item.label }, itemStyle: { borderColor: 'var(--app-surface-color)', borderWidth: 2, ...item.itemStyle } }
    : item)
}

/** 给图表配置补上统一的配色、文字、坐标轴与提示框样式 */
export function applyChartTheme(option: Record<string, any>, theme: AppTheme) {
  return resolveColors({
    color: [1, 2, 3, 4, 5, 6].map(index => `var(--app-chart-${index})`),
    ...option,
    textStyle: { color: 'var(--app-text-color-regular)', ...option.textStyle },
    series: withLabelDefaults(option.series),
    ...(option.xAxis && { xAxis: withAxisDefaults(option.xAxis) }),
    ...(option.yAxis && { yAxis: withAxisDefaults(option.yAxis) }),
    ...(option.legend && { legend: { textStyle: { color: 'var(--app-text-color-regular)' }, inactiveColor: 'var(--app-text-color-disabled)', ...option.legend } }),
    ...(option.tooltip && {
      tooltip: {
        backgroundColor: 'var(--app-surface-color)',
        borderColor: 'var(--app-border-color)',
        ...option.tooltip,
        textStyle: { color: 'var(--app-text-color-primary)', fontSize: 12, ...option.tooltip.textStyle },
      },
    }),
  }, CHART_TOKENS[theme])
}
