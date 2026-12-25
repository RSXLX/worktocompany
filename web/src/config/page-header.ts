/**
 * 不显示统一页头的页面：自带标题、或内容要占满整个面板（看板、聊天、设计器）的页面。
 * 以 /* 结尾时匹配该路径下的全部页面
 */
const PAGE_HEADER_EXCLUDES = [
  '/index',
  '/user/profile',
  '/oa/home',
  '/hrm/home',
  '/hrm/portal/home',
  '/fms/home',
  '/pms/pm/workbench',
  '/iot/home',
  '/mall/home',
  '/ai/home',
  '/wms/home',
  '/bpm/manager/model/*'
]

/** 页面是否显示统一页头 */
export const hasPageHeader = (path: string): boolean =>
  !PAGE_HEADER_EXCLUDES.some((item) =>
    item.endsWith('/*') ? path.startsWith(item.slice(0, -1)) : path === item
  )
