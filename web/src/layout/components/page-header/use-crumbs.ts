import type { NavNode } from '@/layout/components/nav'
import type { RouteLocationNormalizedLoaded } from 'vue-router'

import { useNav } from '@/layout/components/nav'
import { getRouteTitle } from '@/utils/route-title'

/** 当前页面的标题与上级路径；详情等隐藏页面的上级是所属菜单（meta.activeMenu） */
export const useCrumbs = () => {
  const route = useRoute()
  const { activeKey, activeTrail } = useNav()

  // 刷新标签页会经过 /redirect 中转页，期间保持原来的标题
  const current = shallowRef<RouteLocationNormalizedLoaded>({ ...route })
  watch(
    () => route.fullPath,
    () => {
      if (!route.path.startsWith('/redirect/')) {
        current.value = { ...route }
      }
    }
  )

  const title = computed(() => getRouteTitle(current.value.meta))
  const parents = computed((): NavNode[] => {
    const isMenuPage = current.value.path === activeKey.value
    const trail = isMenuPage ? activeTrail.value.slice(0, -1) : activeTrail.value
    return trail.filter((node, index) => {
      const next = trail[index + 1]?.title ?? title.value
      return node.title !== next // 相邻同名的层级只显示一次
    })
  })

  return { current, title, parents }
}
