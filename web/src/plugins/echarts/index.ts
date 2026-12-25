import * as echarts from 'echarts/core'

import {
  BarChart,
  EffectScatterChart,
  FunnelChart,
  GaugeChart,
  HeatmapChart,
  LineChart,
  LinesChart,
  MapChart,
  PictorialBarChart,
  PieChart,
  RadarChart,
  ScatterChart
} from 'echarts/charts'

import {
  AriaComponent,
  DatasetComponent,
  DataZoomComponent,
  GridComponent,
  LegendComponent,
  ParallelComponent,
  PolarComponent,
  TitleComponent,
  ToolboxComponent,
  TooltipComponent,
  VisualMapComponent
} from 'echarts/components'

import { CanvasRenderer } from 'echarts/renderers'

import {
  createChartTheme,
  DARK_CHART_THEME,
  DARK_CHART_TOKENS,
  LIGHT_CHART_THEME,
  LIGHT_CHART_TOKENS
} from './theme'

echarts.use([
  LegendComponent,
  TitleComponent,
  TooltipComponent,
  ToolboxComponent,
  DatasetComponent,
  DataZoomComponent,
  GridComponent,
  PolarComponent,
  AriaComponent,
  ParallelComponent,
  VisualMapComponent,
  BarChart,
  LineChart,
  PieChart,
  MapChart,
  CanvasRenderer,
  PictorialBarChart,
  RadarChart,
  GaugeChart,
  FunnelChart,
  // AJ 大屏用到：散点、涟漪散点、路线（地图组件）、热力图
  ScatterChart,
  EffectScatterChart,
  LinesChart,
  HeatmapChart
])

// 使用新的主题名，不覆盖 default / dark：AJ 大屏的组件固定用内置主题
echarts.registerTheme(LIGHT_CHART_THEME, createChartTheme(LIGHT_CHART_TOKENS, false))
echarts.registerTheme(DARK_CHART_THEME, createChartTheme(DARK_CHART_TOKENS, true))

export default echarts
