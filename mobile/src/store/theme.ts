import { defineStore } from 'pinia'

export type AppTheme = 'dark' | 'light'

/** 外观：深色为默认；类名 app-theme-* 的变量见 src/style/tokens.scss */
export const useThemeStore = defineStore(
  'app-theme',
  () => {
    const theme = ref<AppTheme>('dark')

    /** 应用到页面：H5 加在 html 上，弹层也能取到；各端同步系统状态栏的文字颜色 */
    const applyTheme = () => {
      const isDark = theme.value === 'dark'
      // #ifdef H5
      document.documentElement.classList.toggle('app-theme-light', !isDark)
      // #endif
      // #ifndef H5
      uni.setNavigationBarColor({
        frontColor: isDark ? '#ffffff' : '#000000',
        backgroundColor: isDark ? '#0b0b0d' : '#f3f5f9',
        fail: () => {}, // 页面还没有就绪时忽略，下次显示会再设置
      })
      // #endif
    }

    /** 切换外观 */
    const setTheme = (value: AppTheme) => {
      theme.value = value
      applyTheme()
    }

    return { theme, setTheme, applyTheme }
  },
  {
    persist: true,
  },
)
