const TONE_COUNT = 6 // 点缀色数量，见 styles/var.css 的 --app-tone-*

/** 没有头像时的占位配色：按编号取色 */
export function getAvatarStyle(id?: number, avatar?: string) {
  if (avatar) {
    return undefined
  }
  const color = `var(--app-tone-${((id || 0) % TONE_COUNT) + 1})`
  return { backgroundColor: `color-mix(in srgb, ${color} 18%, var(--app-surface-color))`, color }
}
