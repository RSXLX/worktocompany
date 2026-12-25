import { ref } from 'vue'

const visible = ref(false)

const isMac = /mac|iphone|ipad/i.test(navigator.userAgent)

/** 命令面板的开关；侧栏、顶栏的搜索入口共用 */
export const useCommandPalette = () => {
  const openPalette = () => {
    visible.value = true
  }

  return {
    visible,
    openPalette,
    shortcut: isMac ? '⌘K' : 'Ctrl K'
  }
}
