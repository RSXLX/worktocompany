/**
 * 图表主题
 *
 * 1. ECharts 画在 canvas 上，不能直接用 CSS 变量，这里的取值与 styles/var.css 的 --app-chart-*、文字、边框一致，修改时两边同步
 * 2. 分类色顺序固定，相邻两色在红绿色盲模拟下仍可分辨；超过 6 个系列时合并为「其他」，不要循环取色
 */
export interface ChartTokens {
  colors: string[] // 分类色，按系列顺序取用
  tints: string[] // 与 colors 对应的浅底，用于面积、图标底
  sequential: string[] // 单色渐进，由浅到深，用于热力图、地图
  muted: string // 「其他」、对比期等弱化的系列
  success: string
  warning: string
  danger: string
  text: string
  textSecondary: string
  axis: string
  grid: string
  border: string
  surface: string // 卡片底色，也用作相邻图形之间的间隔色
  fill: string // 悬停、未完成部分的底色
}

export const LIGHT_CHART_TOKENS: ChartTokens = {
  colors: ['#4456d9', '#c2622d', '#0a8f72', '#8452bf', '#a8790f', '#b0476f'],
  tints: ['#e6eff9', '#f8e6dc', '#e2f2ed', '#eceaf5', '#f7efd9', '#f7e6ec'],
  sequential: ['#e6eff9', '#c3d8ee', '#96b9de', '#6295ca', '#2f6db3', '#1f4f86'],
  muted: '#b7b4ad',
  success: '#2a7a57',
  warning: '#c98a2b',
  danger: '#bf3a2b',
  text: '#1b2230',
  textSecondary: '#636f84',
  axis: '#667186',
  grid: '#e9ecf2',
  border: '#dce1ea',
  surface: '#ffffff',
  fill: '#edf0f5'
}

export const DARK_CHART_TOKENS: ChartTokens = {
  colors: ['#6f7df0', '#cf7440', '#2f9f8a', '#a077d8', '#b0882c', '#c9628d'],
  tints: ['#22303f', '#3a2a21', '#1e332c', '#2c2a3d', '#362e1b', '#3a2630'],
  sequential: ['#22303f', '#2c4864', '#38648f', '#467fb8', '#6ba2de', '#a5c8ee'],
  muted: '#6b665d',
  success: '#5fbd8f',
  warning: '#dca652',
  danger: '#ee8374',
  text: '#f5f5f7',
  textSecondary: '#9b9ba5',
  axis: '#9b9ba5',
  grid: '#26262b',
  border: '#3a3a42',
  surface: '#17171b',
  fill: '#232328'
}

export const LIGHT_CHART_THEME = 'app-light'
export const DARK_CHART_THEME = 'app-dark'

const FONT_FAMILY =
  "-apple-system, BlinkMacSystemFont, 'PingFang SC', 'HarmonyOS Sans SC', 'MiSans', 'Segoe UI', 'Microsoft YaHei', sans-serif"

/** 由颜色生成 ECharts 主题，图形规格（线宽、圆角、间隔）统一在这里 */
export function createChartTheme(tokens: ChartTokens, isDark: boolean) {
  const axisLabel = { show: true, color: tokens.axis, fontSize: 12 }
  const categoryAxis = {
    axisLine: { show: true, lineStyle: { color: tokens.grid } },
    axisTick: { show: false },
    axisLabel: { ...axisLabel, margin: 10 },
    splitLine: { show: false, lineStyle: { color: [tokens.grid] } },
    splitArea: { show: false },
    nameTextStyle: { color: tokens.axis }
  }
  const valueAxis = {
    axisLine: { show: false, lineStyle: { color: tokens.grid } },
    axisTick: { show: false },
    axisLabel,
    splitLine: { show: true, lineStyle: { color: [tokens.grid], type: 'solid', width: 1 } },
    splitArea: { show: false },
    nameTextStyle: { color: tokens.axis }
  }
  // 相邻的扇形、色块之间留 2px 底色，不描边
  const gap = { borderColor: tokens.surface, borderWidth: 2 }

  return {
    darkMode: isDark,
    color: [...tokens.colors, tokens.muted],
    backgroundColor: 'transparent',
    textStyle: { fontFamily: FONT_FAMILY, color: tokens.textSecondary },
    title: {
      textStyle: { color: tokens.text, fontSize: 14, fontWeight: 500 },
      subtextStyle: { color: tokens.textSecondary, fontSize: 12 }
    },
    legend: {
      // ECharts 6 默认把图例放在底部，会压住没有给底部留白的坐标轴
      top: 0,
      bottom: 'auto',
      icon: 'circle',
      itemWidth: 8,
      itemHeight: 8,
      itemGap: 16,
      textStyle: { color: tokens.textSecondary, fontSize: 12, padding: [0, 0, 0, 2] },
      inactiveColor: tokens.border,
      pageIconColor: tokens.textSecondary,
      pageIconInactiveColor: tokens.border,
      pageTextStyle: { color: tokens.textSecondary }
    },
    tooltip: {
      backgroundColor: tokens.surface,
      borderColor: tokens.border,
      borderWidth: 1,
      borderRadius: 10,
      padding: [10, 12],
      textStyle: { color: tokens.text, fontSize: 13, fontFamily: FONT_FAMILY },
      extraCssText: 'box-shadow: 0 6px 20px -6px rgb(0 0 0 / 16%);',
      axisPointer: {
        lineStyle: { color: tokens.border, width: 1, type: 'solid' },
        crossStyle: { color: tokens.border, width: 1 },
        shadowStyle: { color: tokens.fill, opacity: 0.6 },
        label: { backgroundColor: tokens.textSecondary, color: tokens.surface }
      }
    },
    categoryAxis,
    valueAxis,
    logAxis: valueAxis,
    timeAxis: categoryAxis,
    line: {
      symbol: 'circle',
      symbolSize: 8,
      showSymbol: false,
      lineStyle: { width: 2, cap: 'round', join: 'round' },
      itemStyle: { borderColor: tokens.surface, borderWidth: 2 }
    },
    bar: { barMaxWidth: 24, itemStyle: { borderRadius: 3 } },
    pie: {
      itemStyle: gap,
      label: { color: tokens.textSecondary, fontSize: 12 },
      labelLine: { lineStyle: { color: tokens.border } }
    },
    funnel: {
      itemStyle: gap,
      label: { fontSize: 12 }
    },
    radar: {
      symbol: 'circle',
      symbolSize: 6,
      lineStyle: { width: 2 },
      axisName: { color: tokens.textSecondary },
      axisLine: { lineStyle: { color: tokens.grid } },
      splitLine: { lineStyle: { color: tokens.grid } },
      splitArea: { show: false }
    },
    gauge: {
      progress: { itemStyle: { color: tokens.colors[0] } },
      axisLine: { lineStyle: { color: [[1, tokens.fill]] } },
      axisTick: { lineStyle: { color: tokens.border } },
      splitLine: { lineStyle: { color: tokens.border } },
      axisLabel: { color: tokens.axis },
      title: { color: tokens.textSecondary },
      detail: { color: tokens.text, fontWeight: 600 }
    },
    heatmap: { itemStyle: gap },
    map: {
      itemStyle: { areaColor: tokens.fill, borderColor: tokens.surface, borderWidth: 1 },
      label: { color: tokens.textSecondary },
      emphasis: {
        label: { color: tokens.text },
        itemStyle: { areaColor: tokens.border }
      }
    },
    geo: {
      itemStyle: { areaColor: tokens.fill, borderColor: tokens.surface, borderWidth: 1 },
      label: { color: tokens.textSecondary },
      emphasis: {
        label: { color: tokens.text },
        itemStyle: { areaColor: tokens.border }
      }
    },
    visualMap: {
      color: [...tokens.sequential].reverse(),
      textStyle: { color: tokens.textSecondary }
    },
    dataZoom: {
      borderColor: 'transparent',
      backgroundColor: tokens.fill,
      fillerColor: isDark ? 'rgb(255 255 255 / 8%)' : 'rgb(38 54 93 / 8%)',
      handleStyle: { color: tokens.surface, borderColor: tokens.border },
      moveHandleStyle: { color: tokens.border },
      textStyle: { color: tokens.axis }
    },
    toolbox: {
      iconStyle: { borderColor: tokens.axis },
      emphasis: { iconStyle: { borderColor: tokens.text } }
    },
    markLine: {
      symbol: 'none',
      lineStyle: { color: tokens.axis, type: 'dashed', width: 1.5 },
      label: { color: tokens.textSecondary }
    },
    markPoint: { label: { color: tokens.surface } }
  }
}
