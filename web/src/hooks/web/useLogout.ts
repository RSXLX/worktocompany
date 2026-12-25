import { ElMessageBox } from 'element-plus'

import router from '@/router'
import { useUserStoreWithOut } from '@/store/modules/user'

/** 确认后退出登录，并回到登录页 */
export const useLogout = () => {
  const { t } = useI18n()

  const logout = async () => {
    try {
      await ElMessageBox.confirm(t('common.loginOutMessage'), t('common.loginOut'), {
        confirmButtonText: t('common.loginOut'),
        cancelButtonText: t('common.cancel')
      })
    } catch {
      return
    }
    // 登出接口失败时本地登录态（含标签页）已清理，同样回到登录页
    await useUserStoreWithOut()
      .loginOut()
      .catch(() => {})
    router.replace('/login?redirect=/index')
  }

  return { logout }
}
