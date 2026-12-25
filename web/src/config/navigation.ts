import type { IconTone } from '@/components/icon-tile'

/** 侧栏分组：按一级菜单路径归类；未列出的一级菜单（如自行新增的）归入「更多」 */
export interface NavGroupConfig {
  key: string
  title: string // 语言 key
  roots: string[] // 一级菜单路径，按此顺序显示
}

export const NAV_GROUPS: NavGroupConfig[] = [
  { key: 'office', title: 'nav.groupOffice', roots: ['/oa', '/bpm', '/pms', '/im'] },
  { key: 'people', title: 'nav.groupPeople', roots: ['/hrm', '/fms'] },
  {
    key: 'business',
    title: 'nav.groupBusiness',
    roots: ['/crm', '/erp', '/mall', '/member', '/pay', '/mp']
  },
  { key: 'supply', title: 'nav.groupSupply', roots: ['/mes', '/wms', '/iot'] },
  { key: 'data', title: 'nav.groupData', roots: ['/report', '/ai'] },
  { key: 'platform', title: 'nav.groupPlatform', roots: ['/system', '/infra'] }
]

// 初始菜单数据里一级菜单的图标。图标按源码中出现的名称打包，写在这里首屏就不用再加载整套图标：
// lucide:briefcase-business lucide:workflow lucide:folder-kanban lucide:messages-square
// lucide:users-round lucide:landmark lucide:handshake lucide:package lucide:store lucide:id-card
// lucide:credit-card lucide:megaphone lucide:factory lucide:warehouse lucide:router
// lucide:chart-pie lucide:sparkles lucide:settings lucide:server

/** 一级菜单图标的颜色；未列出的用文字色 */
export const NAV_TONES: Record<string, IconTone> = {
  '/oa': 'blue',
  '/bpm': 'violet',
  '/pms': 'teal',
  '/im': 'rust',
  '/hrm': 'plum',
  '/fms': 'ochre',
  '/crm': 'rust',
  '/erp': 'blue',
  '/mall': 'plum',
  '/member': 'violet',
  '/pay': 'teal',
  '/mp': 'ochre',
  '/mes': 'blue',
  '/wms': 'ochre',
  '/iot': 'teal',
  '/report': 'violet',
  '/ai': 'rust'
}

/** 侧栏顶部的固定入口：每天都会用到的页面；没有对应菜单权限时不显示 */
export interface NavPinnedConfig {
  path: string
  title: string // 语言 key
  icon: string
  tone: IconTone
  badge?: 'todo'
}

export const NAV_PINNED: NavPinnedConfig[] = [
  { path: '/index', title: 'nav.home', icon: 'lucide:house', tone: 'violet' },
  { path: '/bpm/task/todo', title: 'nav.todo', icon: 'lucide:inbox', tone: 'rust', badge: 'todo' },
  { path: '/oa/task/my', title: 'nav.myTask', icon: 'lucide:circle-check-big', tone: 'teal' },
  {
    path: '/oa/schedule/calendar',
    title: 'nav.schedule',
    icon: 'lucide:calendar-days',
    tone: 'blue'
  },
  { path: '/oa/contact', title: 'nav.contact', icon: 'lucide:contact', tone: 'plum' }
]
