/**
 * 主题色：浅色、深色各取一个值。默认色（浅色靛蓝、深色白）不在这里取值，由 styles/var.css 提供。
 * 颜色需为 6 位十六进制，色阶由 store/modules/app.ts 计算
 */
export interface ThemeColor {
  key: string
  title: string // 语言 key
  light: string
  dark: string
}

export const DEFAULT_THEME_COLOR = 'island'

export const THEME_COLORS: ThemeColor[] = [
  { key: DEFAULT_THEME_COLOR, title: 'setting.colorIsland', light: '#4456d9', dark: '#ffffff' },
  { key: 'sky', title: 'setting.colorSky', light: '#2f68b8', dark: '#7ac7ff' },
  { key: 'mint', title: 'setting.colorMint', light: '#127565', dark: '#80d9bd' },
  { key: 'violet', title: 'setting.colorViolet', light: '#7d4bb8', dark: '#bfadff' },
  { key: 'peach', title: 'setting.colorPeach', light: '#a8531b', dark: '#ffb87d' },
  { key: 'ink', title: 'setting.colorInk', light: '#1b2230', dark: '#cbcbd2' }
]

/** 取主题色；未知的 key 回退默认色 */
export const getThemeColor = (key?: string): ThemeColor =>
  THEME_COLORS.find((item) => item.key === key) || THEME_COLORS[0]
