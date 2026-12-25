/**
 * 配置浏览器本地存储的方式，可直接存储对象数组。
 */

import WebStorageCache from 'web-storage-cache'

type CacheType = 'localStorage' | 'sessionStorage'

export const CACHE_KEY = {
  // 用户相关
  ROLE_ROUTERS: 'roleRouters',
  USER: 'user',
  VisitTenantId: 'visitTenantId',
  // 外观：true 深色、false 浅色、'system' 跟随系统，没有该项时为深色；index.html 首屏脚本同样读取它，修改格式时两处同步
  IS_DARK: 'isDark',
  LANG: 'lang',
  // 界面偏好：布局、主题色、标签页等，见 store/modules/app.ts
  PREFERENCES: 'preferences',
  // 侧栏折叠状态
  COLLAPSE: 'collapse',
  DICT_CACHE: 'dictCache',
  // 登录表单
  LoginForm: 'loginForm',
  TenantId: 'tenantId'
}

/** 获取本地或会话存储缓存 */
export const useCache = (type: CacheType = 'localStorage') => {
  const wsCache: WebStorageCache = new WebStorageCache({
    storage: type
  })

  return {
    wsCache
  }
}

/** 清除用户信息、路由和访问租户缓存 */
export const deleteUserCache = () => {
  const { wsCache } = useCache()
  wsCache.delete(CACHE_KEY.USER)
  wsCache.delete(CACHE_KEY.ROLE_ROUTERS)
  wsCache.delete(CACHE_KEY.VisitTenantId)
  // 注意，不要清理 LoginForm 登录表单
}
