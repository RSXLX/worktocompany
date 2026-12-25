import { ref } from 'vue'

const lockDialogVisible = ref(false)

/** 锁屏设置弹窗：用户菜单、命令面板共用，弹窗本身挂在布局根节点 */
export const useLockScreen = () => {
  const openLockDialog = () => {
    lockDialogVisible.value = true
  }

  return { lockDialogVisible, openLockDialog }
}
