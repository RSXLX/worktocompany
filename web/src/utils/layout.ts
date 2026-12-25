import type { LayoutType } from '@/types/layout'

const LAYOUTS: LayoutType[] = ['sidebar', 'dual', 'top']

/** 规范布局值，不支持时回退侧边导航 */
export const normalizeLayout = (layout?: string | null): LayoutType =>
  LAYOUTS.includes(layout as LayoutType) ? (layout as LayoutType) : 'sidebar'

/** 获取路径的一级路径 */
export const getRootPath = (path = '/'): string => {
  const [first] = path.split('/').filter(Boolean)
  return first ? `/${first}` : '/'
}
