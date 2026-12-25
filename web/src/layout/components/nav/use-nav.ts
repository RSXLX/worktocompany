import type { NavGroup, NavNode } from './types'

import { createSharedComposable, useLocalStorage } from '@vueuse/core'

import { NAV_GROUPS, NAV_PINNED, NAV_TONES } from '@/config/navigation'
import router from '@/router'
import { useAppStore } from '@/store/modules/app'
import { usePermissionStore } from '@/store/modules/permission'
import { openWindow } from '@/utils/window'

import { buildNavNode, findNavTrail } from './build-nav'
import { useInbox } from './use-inbox'

/** 双栏、顶部导航中「工作台」这一项的键：它的下级是固定入口 */
export const WORKSPACE_KEY = 'workspace'

/** 导航数据与状态：侧栏、双栏、顶部导航和手机抽屉共用 */
export const useNav = createSharedComposable(() => {
  const { t } = useI18n()
  const appStore = useAppStore()
  const permissionStore = usePermissionStore()
  const { todoCount } = useInbox()

  // 一级菜单；首页在固定入口里，不重复出现
  const roots = computed(() =>
    permissionStore.getRouters
      .filter((route) => route.path !== '/')
      .map((route) => buildNavNode(route))
      .filter((node): node is NavNode => !!node)
      .map((node): NavNode => ({ ...node, tone: NAV_TONES[node.key] }))
  )

  // 按业务分组；没有归类的一级菜单放在最后的「更多」
  const groups = computed((): NavGroup[] => {
    const rest = new Set(roots.value)
    const take = (path: string) => {
      const node = roots.value.find((item) => item.key === path)
      if (node) {
        rest.delete(node)
      }
      return node
    }
    const result = NAV_GROUPS.map((group) => ({
      key: group.key,
      title: t(group.title),
      roots: group.roots.map(take).filter((node): node is NavNode => !!node)
    }))
    result.push({ key: 'more', title: t('nav.groupMore'), roots: [...rest] })
    return result.filter((group) => group.roots.length)
  })

  // 固定入口：只显示有权限（已注册路由）的页面
  const pinned = computed((): NavNode[] => {
    void permissionStore.getRouters // 菜单加载后重新判断路由是否存在
    return NAV_PINNED.filter((item) =>
      router.resolve(item.path).matched.some((record) => record.path === item.path)
    ).map((item) => ({
      key: item.path,
      title: t(item.title),
      icon: item.icon,
      tone: item.tone,
      children: [],
      to: { path: item.path },
      badge: item.badge === 'todo' ? todoCount.value : undefined
    }))
  })

  // 双栏、顶部导航的一级项：工作台 + 全部一级菜单（按分组顺序）
  const rootItems = computed((): NavNode[] => [
    {
      key: WORKSPACE_KEY,
      title: t('nav.workspace'),
      icon: 'lucide:house',
      tone: 'violet',
      children: pinned.value,
      badge: todoCount.value
    },
    ...groups.value.flatMap((group) => group.roots)
  ])

  // 当前页面对应的菜单：详情等隐藏页面以 activeMenu 为准；刷新用的 /redirect 中转页不改变选中项
  const activeKey = ref('')
  const activeTrail = computed((): NavNode[] => {
    const trail = findNavTrail(roots.value, activeKey.value)
    if (trail.length) {
      return trail
    }
    const root = roots.value.find((node) => activeKey.value.startsWith(`${node.key}/`))
    return root ? [root] : []
  })
  const activeRootKey = computed(() =>
    pinned.value.some((node) => node.key === activeKey.value) || !activeTrail.value.length
      ? WORKSPACE_KEY
      : activeTrail.value[0].key
  )

  const expandedKeys = ref(new Set<string>())
  const collapsedGroups = useLocalStorage<string[]>('navCollapsedGroups', [])
  const selectedRootKey = ref(WORKSPACE_KEY) // 双栏、顶部导航中正在浏览的一级项
  const selectedRoot = computed(() =>
    rootItems.value.find((node) => node.key === selectedRootKey.value)
  )
  const drawerVisible = ref(false) // 手机上的导航抽屉

  /** 展开、收起目录；手风琴模式下同级只保留一个展开 */
  function toggleNode(node: NavNode, siblings: NavNode[]) {
    const keys = new Set(expandedKeys.value)
    if (keys.has(node.key)) {
      keys.delete(node.key)
    } else {
      if (appStore.getUniqueOpened) {
        siblings.forEach((item) => keys.delete(item.key))
      }
      keys.add(node.key)
    }
    expandedKeys.value = keys
  }

  function toggleGroup(key: string) {
    collapsedGroups.value = collapsedGroups.value.includes(key)
      ? collapsedGroups.value.filter((item) => item !== key)
      : [...collapsedGroups.value, key]
  }

  /** 展开当前页面所在的目录。固定入口的页面已在顶部高亮，不再展开菜单树 */
  function expandActive() {
    const folders = activeTrail.value.filter((node) => node.children.length)
    if (!folders.length || activeRootKey.value === WORKSPACE_KEY) {
      return
    }
    const keys = new Set(appStore.getUniqueOpened ? [] : expandedKeys.value)
    folders.forEach((node) => keys.add(node.key))
    expandedKeys.value = keys
  }

  function getHref(node: NavNode) {
    if (node.link) {
      return node.link
    }
    try {
      return node.to ? router.resolve(node.to).href : undefined
    } catch {
      return undefined // 路由已被移除
    }
  }

  /** 打开页面；外链在新窗口打开 */
  function openNode(node: NavNode) {
    drawerVisible.value = false
    if (node.link) {
      openWindow(node.link)
    } else if (node.to && getHref(node) !== router.currentRoute.value.fullPath) {
      router.push(node.to)
    }
  }

  /** 选择一级项：有下级时只切换列表，不离开当前页面 */
  function selectRoot(node: NavNode) {
    selectedRootKey.value = node.key
    if (!node.children.length) {
      openNode(node)
    }
  }

  watch(
    [() => router.currentRoute.value, roots],
    ([route]) => {
      if (route.path.startsWith('/redirect/')) {
        return
      }
      activeKey.value = route.meta.activeMenu || route.path
      // 正在浏览的一级项里就有当前页面时不切换，避免从菜单进入固定入口页面时列表跳走
      if (activeTrail.value[0]?.key !== selectedRootKey.value) {
        selectedRootKey.value = activeRootKey.value
      }
      expandActive()
    },
    { immediate: true }
  )

  return {
    roots,
    groups,
    pinned,
    rootItems,
    activeKey,
    activeTrail,
    activeRootKey,
    expandedKeys,
    collapsedGroups,
    selectedRoot,
    selectedRootKey,
    drawerVisible,
    toggleNode,
    toggleGroup,
    getHref,
    openNode,
    selectRoot
  }
})
