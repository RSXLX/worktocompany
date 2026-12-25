import { defineStore } from 'pinia'

import { DEFAULT_THEME_COLOR, getThemeColor } from '@/config/theme'
import { CACHE_KEY, useCache } from '@/hooks/web/useCache'
import { ElementPlusSize } from '@/types/elementPlus'
import { LayoutType, ThemeMode } from '@/types/layout'
import { setCssVar } from '@/utils'
import { getCssColorVariable, hexToRGB, mix } from '@/utils/color'
import { normalizeLayout } from '@/utils/layout'

import { store } from '../index'

const { wsCache } = useCache()

/** 可在「外观设置」中修改并持久化的偏好 */
export interface AppPreferences {
  layout: LayoutType // 导航布局
  themeColor: string // 主题色，见 config/theme.ts
  tagsView: boolean // 顶栏显示标签页；关闭时显示面包屑
  pageHeader: boolean // 页面标题与面包屑
  uniqueOpened: boolean // 侧栏只保持一个菜单展开
  currentSize: ElementPlusSize // 组件尺寸
  footer: boolean // 页脚
  greyMode: boolean // 灰色模式
  watermark: string // 水印文字，空为不显示
}

export const DEFAULT_PREFERENCES: AppPreferences = {
  layout: 'sidebar',
  themeColor: DEFAULT_THEME_COLOR,
  tagsView: true,
  pageHeader: true,
  uniqueOpened: false,
  currentSize: 'default',
  footer: false,
  greyMode: false,
  watermark: ''
}

const SIZE_MAP: ElementPlusSize[] = ['default', 'large', 'small']
const PRIMARY_LIGHT_LEVELS = [3, 5, 7, 8, 9]
const COLOR_TYPES = ['primary', 'success', 'warning', 'danger', 'error', 'info']

const systemDark = window.matchMedia('(prefers-color-scheme: dark)')

/** 读取缓存的偏好：缺少的项取默认值，不认识的布局、尺寸回退默认 */
const loadPreferences = (): AppPreferences => {
  const cached = wsCache.get(CACHE_KEY.PREFERENCES) || {}
  const preferences = { ...DEFAULT_PREFERENCES, ...cached }
  return {
    ...preferences,
    layout: normalizeLayout(preferences.layout),
    themeColor: getThemeColor(preferences.themeColor).key,
    currentSize: SIZE_MAP.includes(preferences.currentSize) ? preferences.currentSize : 'default'
  }
}

/** 已保存的外观；没有选择过时为深色 */
const loadThemeMode = (): ThemeMode => {
  const cached: boolean | 'system' | null = wsCache.get(CACHE_KEY.IS_DARK)
  if (cached === 'system') {
    return 'system'
  }
  return cached === false ? 'light' : 'dark'
}

const isDarkMode = (mode: ThemeMode) => (mode === 'system' ? systemDark.matches : mode === 'dark')

interface AppState {
  title: string
  pageLoading: boolean
  mobile: boolean
  collapse: boolean
  isDark: boolean
  themeMode: ThemeMode
  sizeMap: ElementPlusSize[]
  preferences: AppPreferences
}

export const useAppStore = defineStore('app', {
  state: (): AppState => {
    const themeMode = loadThemeMode()
    return {
      title: import.meta.env.VITE_APP_TITLE, // 系统名称
      pageLoading: false, // 路由跳转 loading
      mobile: false, // 是否为手机宽度，由 ConfigGlobal 维护
      collapse: wsCache.get(CACHE_KEY.COLLAPSE) === true, // 侧栏折叠（桌面端）
      isDark: isDarkMode(themeMode),
      themeMode,
      sizeMap: SIZE_MAP,
      preferences: loadPreferences()
    }
  },
  getters: {
    getTitle(): string {
      return this.title
    },
    getPageLoading(): boolean {
      return this.pageLoading
    },
    getMobile(): boolean {
      return this.mobile
    },
    getCollapse(): boolean {
      return this.collapse
    },
    getIsDark(): boolean {
      return this.isDark
    },
    getThemeMode(): ThemeMode {
      return this.themeMode
    },
    // 手机上固定为侧边导航（抽屉），不影响已保存的选择
    getLayout(): LayoutType {
      return this.mobile ? 'sidebar' : this.preferences.layout
    },
    getSizeMap(): ElementPlusSize[] {
      return this.sizeMap
    },
    getCurrentSize(): ElementPlusSize {
      return this.preferences.currentSize
    },
    getTagsView(): boolean {
      return this.preferences.tagsView && !this.mobile
    },
    getPageHeader(): boolean {
      return this.preferences.pageHeader
    },
    getUniqueOpened(): boolean {
      return this.preferences.uniqueOpened
    },
    getFooter(): boolean {
      return this.preferences.footer
    },
    getGreyMode(): boolean {
      return this.preferences.greyMode
    }
  },
  actions: {
    setTitle(title: string) {
      this.title = title
    },
    setPageLoading(pageLoading: boolean) {
      this.pageLoading = pageLoading
    },
    setMobile(mobile: boolean) {
      this.mobile = mobile
    },
    setCollapse(collapse: boolean) {
      this.collapse = collapse
      wsCache.set(CACHE_KEY.COLLAPSE, collapse)
    },
    /** 修改并保存界面偏好 */
    setPreferences(preferences: Partial<AppPreferences>) {
      this.preferences = { ...this.preferences, ...preferences }
      wsCache.set(CACHE_KEY.PREFERENCES, this.preferences)
      if (preferences.themeColor !== undefined) {
        this.renderThemeColor()
      }
    },
    /** 恢复默认偏好，外观恢复为深色 */
    resetPreferences() {
      wsCache.delete(CACHE_KEY.PREFERENCES)
      this.preferences = { ...DEFAULT_PREFERENCES }
      this.setCollapse(false)
      this.setThemeMode('dark')
    },
    /** 设置外观：浅色、深色或跟随系统 */
    setThemeMode(mode: ThemeMode) {
      this.themeMode = mode
      wsCache.set(CACHE_KEY.IS_DARK, mode === 'system' ? mode : mode === 'dark')
      this.isDark = isDarkMode(mode)
      this.renderTheme()
    },
    setIsDark(isDark: boolean) {
      this.setThemeMode(isDark ? 'dark' : 'light')
    },
    setCurrentSize(currentSize: ElementPlusSize) {
      this.setPreferences({ currentSize })
    },
    /** 把明暗与主题色写到根元素；启动时调用一次，之后随设置更新 */
    renderTheme() {
      document.documentElement.classList.toggle('dark', this.isDark)
      document.documentElement.classList.toggle('light', !this.isDark)
      this.renderThemeColor()
    },
    /** 默认主色及其色阶由 var.css 提供；其它主题色写为内联变量，色阶与 Element Plus 的算法一致 */
    renderThemeColor() {
      const { key, light, dark } = getThemeColor(this.preferences.themeColor)
      const style = document.documentElement.style
      const names = [
        '--el-color-primary',
        '--el-color-primary-dark-2',
        '--app-on-primary',
        '--app-primary-hover',
        ...PRIMARY_LIGHT_LEVELS.map((level) => `--el-color-primary-light-${level}`)
      ]
      names.forEach((name) => style.removeProperty(name))
      if (key !== DEFAULT_THEME_COLOR) {
        const color = this.isDark ? dark : light
        const surface = this.isDark ? '#0b0b0d' : '#ffffff'
        setCssVar('--el-color-primary', color)
        setCssVar('--el-color-primary-dark-2', mix(this.isDark ? '#ffffff' : '#000000', color, 0.2))
        setCssVar('--app-on-primary', surface)
        setCssVar('--app-primary-hover', mix(this.isDark ? '#ffffff' : '#000000', color, 0.15))
        PRIMARY_LIGHT_LEVELS.forEach((level) => {
          setCssVar(`--el-color-primary-light-${level}`, mix(surface, color, level / 10))
        })
      }
      // 供 rgb(var(--el-color-*-rgb) / x%) 使用
      COLOR_TYPES.forEach((type) => {
        const value = getCssColorVariable(`--el-color-${type}`)
        const rgb = value && hexToRGB(value).match(/\((\d+,\d+,\d+)\)/)?.[1]
        if (rgb) {
          setCssVar(`--el-color-${type}-rgb`, rgb)
        }
      })
    }
  },
  persist: false
})

// 跟随系统时，系统明暗变化立即生效
systemDark.addEventListener('change', () => {
  const appStore = useAppStoreWithOut()
  if (appStore.themeMode === 'system') {
    appStore.setThemeMode('system')
  }
})

/** 在 setup 外获取应用 Store */
export const useAppStoreWithOut = () => {
  return useAppStore(store)
}
