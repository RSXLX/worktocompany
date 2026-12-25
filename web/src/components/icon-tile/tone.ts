/** 点缀色：图标、标签、头像共用，色值见 var.css 的 --app-tone-1..6 */
export type IconTone = 'neutral' | 'blue' | 'rust' | 'teal' | 'violet' | 'ochre' | 'plum'

const TONES: IconTone[] = ['blue', 'rust', 'teal', 'violet', 'ochre', 'plum']

export const getToneColor = (tone: IconTone = 'neutral') =>
  tone === 'neutral' ? 'var(--el-text-color-regular)' : `var(--app-tone-${TONES.indexOf(tone) + 1})`
