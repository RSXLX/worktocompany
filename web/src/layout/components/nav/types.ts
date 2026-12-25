import type { IconTone } from '@/components/icon-tile'
import type { RouteLocationRaw } from 'vue-router'

/** 导航节点：目录有 children，页面有 to 或 link */
export interface NavNode {
  key: string // 解析参数后的完整路径，在导航中唯一
  title: string
  icon?: string
  tone?: IconTone // 图标颜色，只有一级项有
  children: NavNode[]
  to?: RouteLocationRaw // 站内页面
  link?: string // 外链，新窗口打开
  badge?: number // 计数，0 不显示
}

/** 侧栏分组 */
export interface NavGroup {
  key: string
  title: string
  roots: NavNode[]
}
