/** 菜单图标用的点缀色，对应 src/style/tokens.scss 的 --app-tone-1..6 */
const TONE_HUES = [205, 25, 165, 260, 42, 335]

/** 按色相归到最接近的点缀色：菜单配置里三十多种颜色收成六种，深浅色下都看得清 */
function getTone(hex?: string): number {
  const match = /^#([\da-f]{2})([\da-f]{2})([\da-f]{2})$/i.exec(hex || '')
  if (!match) {
    return 1
  }
  const [r, g, b] = match.slice(1).map(value => Number.parseInt(value, 16) / 255)
  const max = Math.max(r, g, b)
  const delta = max - Math.min(r, g, b)
  if (!delta) {
    return 1
  }
  const sector = max === r ? ((g - b) / delta) % 6 : max === g ? (b - r) / delta + 2 : (r - g) / delta + 4
  const hue = (sector * 60 + 360) % 360
  const distance = (target: number) => Math.min(Math.abs(hue - target), 360 - Math.abs(hue - target))
  return TONE_HUES.reduce((best, target, index) => distance(target) < distance(TONE_HUES[best]) ? index : best, 0) + 1
}

/** 菜单图标的文字色与浅底色 */
export function getIconStyle(hex?: string) {
  const tone = getTone(hex)
  return {
    color: `var(--app-tone-${tone})`,
    backgroundColor: `var(--app-tone-${tone}-tint)`,
  }
}
