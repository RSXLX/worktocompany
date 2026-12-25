import { DARK_CHART_TOKENS, LIGHT_CHART_TOKENS } from '@/plugins/echarts/theme'
import { useAppStore } from '@/store/modules/app'

/**
 * 图表里需要显式指定颜色时使用，随明暗切换
 *
 * 普通系列不用指定颜色，主题会按顺序分配；只在颜色有固定含义（如成功、失败）或自绘图形时取用
 */
export const useChartTokens = () => {
  const appStore = useAppStore()
  return computed(() => (appStore.getIsDark ? DARK_CHART_TOKENS : LIGHT_CHART_TOKENS))
}
