export const CHART_COLORS = ['var(--app-chart-1)', 'var(--app-chart-2)', 'var(--app-chart-3)', 'var(--app-chart-4)', 'var(--app-chart-5)', 'var(--app-chart-6)'] // 图表与头像的配色

/** 没有头像时的占位配色：按编号取色 */
export function getAvatarStyle(id?: number, avatar?: string) {
  if (avatar) {
    return undefined
  }
  const color = CHART_COLORS[(id || 0) % (CHART_COLORS.length - 1)]
  return { backgroundColor: `color-mix(in srgb, ${color} 14%, transparent)`, color }
}
