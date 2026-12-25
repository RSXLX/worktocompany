<script lang="ts" setup>
import type { RouteLocationNormalizedLoaded, RouteLocationRaw } from 'vue-router'
import type { ContextMenuSchema } from '@/layout/components/context-menu'

import { computed, nextTick, ref, unref, watch } from 'vue'
import { useRouter } from 'vue-router'

import { useTemplateRefsList } from '@vueuse/core'

import { usePermissionStore } from '@/store/modules/permission'
import { useTagsViewStore } from '@/store/modules/tagsView'
import { useI18n } from '@/hooks/web/useI18n'
import { ContextMenu, ContextMenuExpose } from '@/layout/components/context-menu'
import { useDesign } from '@/hooks/web/useDesign'
import { useTagsView } from '@/hooks/web/useTagsView'
import { getRouteTitle } from '@/utils/route-title'
import { cloneDeep } from '@/utils'

import { filterAffixTags } from './helper'

defineOptions({ name: 'TagsView' })

const { getPrefixCls } = useDesign()

const prefixCls = getPrefixCls('tags-view')

const { t } = useI18n()

const { currentRoute, push, hasRoute } = useRouter()

const { closeAll, closeLeft, closeRight, closeOther, closeCurrent, refreshPage } = useTagsView()

const permissionStore = usePermissionStore()

const routers = computed(() => permissionStore.getRouters)

const tagsViewStore = useTagsViewStore()

const visitedViews = computed(() => tagsViewStore.getVisitedViews)

const affixTagArr = ref<RouteLocationNormalizedLoaded[]>([])

// 当前路由对应的 tag（按 fullPath 匹配，保留同一路径不同 query 的多实例）：工具栏的刷新与“更多”操作以它为准，
// 不受右键其它 tag 的影响；当前页不显示 tag（noTagsView）时为 undefined
const activeTag = computed(() =>
  unref(visitedViews).find((v) => v.fullPath === unref(currentRoute).fullPath)
)

const setSelectTag = tagsViewStore.setSelectedTag

/** 初始化tag */
function initTags() {
  affixTagArr.value = filterAffixTags(unref(routers))
  for (const tag of unref(affixTagArr)) {
    // Must have tag name
    if (tag.name) {
      tagsViewStore.addVisitedView(cloneDeep(tag))
    }
  }
}

/** 新增tag */
function addTags() {
  const { name, meta } = unref(currentRoute)
  if (name) {
    setSelectTag(unref(currentRoute))
    // 刷新用的临时 Redirect 页不加 tag，也不重算缓存：避免把刷新时刚删除的目标页缓存在同一次渲染内加回，
    // 到达目标页后再由 addView 重建缓存
    if (name === 'Redirect' && meta?.noTagsView) {
      return
    }
    tagsViewStore.addView(unref(currentRoute))
  }
}

/**
 * 关闭选中的 tag：非当前页的 tag 直接关闭；当前页的 tag 先离开当前页（见 leaveClosingView），成功后才关闭，
 * 跳转被守卫拒绝、被其它导航取代或出错时保留 tag 与缓存。固定 tag 不关闭也不跳转
 */
async function closeSelectedTag(view: RouteLocationNormalizedLoaded) {
  if (view?.meta?.affix) {
    return
  }
  if (isActive(view) && !(await leaveClosingView([view], view))) {
    return
  }
  // 无需跳转而仍停留在该页时保留其 tag（原逻辑为删除后由 toLastView 重新添加）
  if (!isActive(view)) {
    closeCurrent(view)
  }
}

/**
 * tag 对应的路由仍注册在 router 中：tag 带路由名，路由已被移除时按 tag 跳转会在 push 内同步抛出 MATCHER_NOT_FOUND，
 * 因此只把仍注册的 tag 作为关闭后的跳转目标，已移除的 tag 保留在原处
 */
function isRegisteredView(view: RouteLocationNormalizedLoaded) {
  return !view.name || hasRoute(view.name)
}

/** 跳转结果与 push 一致；push 同步抛出的错误也转为失败（返回 true），由调用方保留 tag 与缓存 */
async function tryPush(to: RouteLocationRaw) {
  try {
    return await push(to)
  } catch {
    return true
  }
}

/** 去最后一个 */
function toLastView() {
  const visitedViews = tagsViewStore.getVisitedViews
  const latestView = visitedViews.filter(isRegisteredView).slice(-1)[0]
  if (latestView) {
    tryPush(latestView)
  } else {
    const firstRoute = permissionStore.getAddRouters[0]
    // 动态路由尚未生成、没有首个路由时无处可去，不跳转
    if (!firstRoute) {
      return
    }
    if (
      unref(currentRoute).path === firstRoute.path ||
      unref(currentRoute).path === firstRoute.redirect
    ) {
      addTags()
      return
    }
    // You can set another route
    tryPush(firstRoute.path)
  }
}

/**
 * 当前页的 tag 将被关闭时，先跳转到关闭后应显示的页面：
 * 关闭单个 tag（传入 adjacentTo）时为其右侧最近的、剩余且路由仍注册的 tag，没有时为左侧最近的；
 * 批量关闭时与 toLastView 一致，为剩余且路由仍注册的 tag 的最后一个。
 * 都没有时为首个路由；没有剩余且已在首个路由时不跳转，返回 true 并由调用方保留当前页的 tag。
 * 跳转成功且已离开当前页返回 true；被守卫拒绝、被其它导航取代或出错返回 false，调用方不关闭任何 tag
 */
async function leaveClosingView(
  closing: RouteLocationNormalizedLoaded[],
  adjacentTo?: RouteLocationNormalizedLoaded
) {
  const { path, fullPath } = unref(currentRoute)
  const views = unref(visitedViews)
  const isTarget = (v: RouteLocationNormalizedLoaded) =>
    !closing.some((item) => item.fullPath === v.fullPath) && isRegisteredView(v)
  const index = adjacentTo ? views.findIndex((v) => v.fullPath === adjacentTo.fullPath) : -1
  const latestView =
    index > -1
      ? views.slice(index + 1).find(isTarget) || views.slice(0, index).reverse().find(isTarget)
      : views.filter(isTarget).slice(-1)[0]
  const firstRoute = permissionStore.getAddRouters[0]
  // 没有可跳转的 tag，也没有首个路由（动态路由尚未生成）时无处可去，按跳转失败处理
  if (!latestView && !firstRoute) {
    return false
  }
  if (!latestView && (path === firstRoute.path || path === firstRoute.redirect)) {
    return true
  }
  const failure = await tryPush(latestView || firstRoute.path)
  return !failure && unref(currentRoute).fullPath !== fullPath
}

/**
 * 关闭全部：当前页的 tag 不在关闭范围内时先关闭再 toLastView；
 * 否则先离开当前页，成功后只关闭操作开始时可关闭的 tag（不含跳转后所在页），避免删除跳转期间新增的 tag；
 * 跳转被拒绝、取代或出错时保留全部 tag 与缓存
 */
async function closeAllTags() {
  const closing = getClosableViews(undefined, 'all')
  if (!closing.some((v) => isActive(v))) {
    closeAll(() => {
      toLastView()
    })
    return
  }
  if (!(await leaveClosingView(closing))) {
    return
  }
  closing.filter((v) => !isActive(v)).forEach((v) => closeCurrent(v))
}

type CloseRange = 'left' | 'right' | 'other' | 'all'

/**
 * 对应范围内可关闭（非固定）的 tag，范围与 store 的批量删除一致：
 * left / right 为 view 左侧 / 右侧，other 为 view 以外，all 为全部
 */
function getClosableViews(view: RouteLocationNormalizedLoaded | undefined, range: CloseRange) {
  const views = unref(visitedViews)
  const index = view ? views.findIndex((v) => v.fullPath === view.fullPath) : -1
  return views.filter((v, i) => {
    if (v?.meta?.affix) {
      return false
    }
    if (range === 'all') {
      return true
    }
    if (range === 'other') {
      return v.fullPath !== view?.fullPath
    }
    if (index < 0) {
      return false
    }
    return range === 'left' ? i < index : i > index
  })
}

/** 指定范围内是否有可关闭的标签 */
function hasClosableView(view: RouteLocationNormalizedLoaded | undefined, range: CloseRange) {
  return getClosableViews(view, range).length > 0
}

/**
 * 批量关闭（其它 / 左侧 / 右侧）以触发操作的 tag 为基准：右键菜单为所属 tag，工具栏为当前页的 tag。
 * 当前页的 tag 会被关闭时，先跳转到基准 tag，跳转成功且最终路由不在关闭范围内才关闭；
 * 跳转被守卫拒绝、被其它导航取代或出错时不关闭，保留当前页的 tag 与缓存。
 * 当前页没有 tag 或其 tag 不在关闭范围内时直接关闭，不导航
 */
async function closeTagsAround(
  range: Exclude<CloseRange, 'all'>,
  close: (callback?: Fn, view?: RouteLocationNormalizedLoaded) => void,
  anchor: RouteLocationNormalizedLoaded | undefined
) {
  const isClosing = (fullPath: string) => {
    return getClosableViews(anchor, range).some((v) => v.fullPath === fullPath)
  }
  if (anchor && isClosing(unref(currentRoute).fullPath)) {
    const failure = await tryPush(anchor)
    if (failure || isClosing(unref(currentRoute).fullPath)) {
      return
    }
  }
  close(undefined, anchor)
}

/** 关闭其它 */
function closeOthersTags(view?: RouteLocationNormalizedLoaded) {
  closeTagsAround('other', closeOther, view)
}

/** 重新加载 */
async function refreshSelectedTag(view?: RouteLocationNormalizedLoaded) {
  refreshPage(view)
}

/** 关闭左侧 */
function closeLeftTags(view?: RouteLocationNormalizedLoaded) {
  closeTagsAround('left', closeLeft, view)
}

/** 关闭右侧 */
function closeRightTags(view?: RouteLocationNormalizedLoaded) {
  closeTagsAround('right', closeRight, view)
}

/**
 * 右键菜单与工具栏“更多”菜单共用：view 为右键所属 tag，或工具栏的当前页 tag（activeTag）。
 * 工具栏传入 fromToolbar：当前页没有 tag（view 为 undefined）时刷新仍刷新当前路由，
 * 关闭 / 左侧 / 右侧 / 其它禁用，关闭全部按是否还有可关闭的 tag 判断
 */
function createContextMenu(
  view?: RouteLocationNormalizedLoaded,
  fromToolbar = false
): ContextMenuSchema[] {
  return [
    {
      icon: 'lucide:rotate-cw',
      label: 'common.reload',
      disabled: !fromToolbar && !view?.name,
      command: () => {
        refreshSelectedTag(view)
      }
    },
    {
      icon: 'lucide:x',
      label: 'common.closeTab',
      disabled: !view || !!view.meta?.affix,
      command: () => {
        if (view) {
          closeSelectedTag(view)
        }
      }
    },
    {
      divided: true,
      icon: 'lucide:arrow-left-to-line',
      label: 'common.closeTheLeftTab',
      disabled: !hasClosableView(view, 'left'),
      command: () => {
        closeLeftTags(view)
      }
    },
    {
      icon: 'lucide:arrow-right-to-line',
      label: 'common.closeTheRightTab',
      disabled: !hasClosableView(view, 'right'),
      command: () => {
        closeRightTags(view)
      }
    },
    {
      divided: true,
      icon: 'lucide:copy-x',
      label: 'common.closeOther',
      disabled: !view || !hasClosableView(view, 'other'),
      command: () => {
        closeOthersTags(view)
      }
    },
    {
      icon: 'lucide:square-x',
      label: 'common.closeAll',
      disabled: !hasClosableView(view, 'all'),
      command: () => {
        closeAllTags()
      }
    }
  ]
}

// 根元素：只在本组件内查找当前 tag（不使用 document 全局 class 查询）
const tagsViewRef = ref<HTMLElement>()

// 标签列表的横向滚动容器
const scrollRef = ref<HTMLElement>()

/** 系统开启“减少动态效果”时立即滚动 */
function getScrollBehavior(): ScrollBehavior {
  return window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'
}

/** 滚轮的纵向滚动转为横向 */
function handleWheel(event: WheelEvent) {
  if (scrollRef.value && !event.deltaX) {
    scrollRef.value.scrollLeft += event.deltaY
  }
}

/**
 * 滚动到当前 tag：按可见性取“最近”位置，已完整可见时不滚动；
 * 只滚动标签栏横向滚动容器，不连带滚动外层页面
 */
async function moveToCurrentTag() {
  await nextTick()
  const wrap$ = unref(scrollRef)
  const active$ = unref(tagsViewRef)?.querySelector<HTMLElement>(`.${prefixCls}__item.is-active`)
  if (!wrap$ || !active$) {
    return
  }
  const wrapRect = wrap$.getBoundingClientRect()
  const activeRect = active$.getBoundingClientRect()
  const offset =
    activeRect.left < wrapRect.left
      ? activeRect.left - wrapRect.left
      : activeRect.right > wrapRect.right
        ? activeRect.right - wrapRect.right
        : 0
  if (!offset) {
    return
  }
  wrap$.scrollBy({ left: offset, behavior: getScrollBehavior() })
}

/** 是否是当前tag */
function isActive(route: RouteLocationNormalizedLoaded): boolean {
  return route.fullPath === unref(currentRoute).fullPath
}

/** tag 展示标题：后端菜单原文不翻译（getRouteTitle），同一路径同名标题的多实例带序号后缀 */
function getTagTitle(route: RouteLocationNormalizedLoaded): string {
  const title = getRouteTitle(route?.meta)
  return route?.meta?.titleSuffix ? `${title} (${route.meta.titleSuffix})` : title
}

// 所有右键菜单组件的元素
const itemRefs = useTemplateRefsList<ComponentRef<typeof ContextMenu & ContextMenuExpose>>()

/**
 * 右键菜单打开时关闭其它 tag 的菜单（同一时刻只显示一个右键菜单）。菜单命令与禁用状态直接取所属 tag，
 * 不改写选中的 tag：selectedTag 始终为当前路由，供 setTitle 等按当前页定位
 */
function visibleChange(visible: boolean, tagItem: RouteLocationNormalizedLoaded) {
  if (!visible) {
    return
  }
  for (const v of unref(itemRefs)) {
    if (tagItem.fullPath !== v.tagItem.fullPath) {
      v.elDropdownMenuRef?.handleClose()
    }
  }
}

/**
 * 正文链接点击：路由已被移除时阻止默认行为，不走可能残留的旧 href；
 * 否则由 RouterLink 的 navigate 导航（带修饰键时交给浏览器）
 */
function onLinkClick(
  e: MouseEvent,
  item: RouteLocationNormalizedLoaded,
  navigate: (e?: MouseEvent) => unknown
) {
  if (isRegisteredView(item)) {
    navigate(e)
  } else {
    e.preventDefault()
  }
}

/** 中键点击时关闭标签 */
function closeTabOnMouseMidClick(e: MouseEvent, item: RouteLocationNormalizedLoaded) {
  // 中键：button === 1
  if (e.button === 1) {
    e.preventDefault()
    e.stopPropagation()
    closeSelectedTag(item)
  }
}

watch(
  () => currentRoute.value,
  () => {
    addTags()
    moveToCurrentTag()
  }
)

onBeforeMount(() => {
  initTags()
  addTags()
})
</script>

<template>
  <div :id="prefixCls" ref="tagsViewRef" :class="prefixCls">
    <div ref="scrollRef" :class="`${prefixCls}__list`" @wheel.passive="handleWheel">
      <ContextMenu
        v-for="item in visitedViews"
        :key="item.fullPath"
        :ref="itemRefs.set"
        :class="[
          `${prefixCls}__item`,
          { 'is-active': isActive(item), 'is-affix': item?.meta?.affix }
        ]"
        :schema="createContextMenu(item)"
        :tag-item="item"
        @auxclick="closeTabOnMouseMidClick($event, item)"
        @visible-change="visibleChange"
      >
        <div :class="`${prefixCls}__body`">
          <!-- 链接目标统一用 fullPath：路由已被移除时按名称解析会抛错，fullPath 解析不抛错；
            只有路由仍注册才带 href。Enter 的 keydown 不冒泡到 ContextMenu 触发器，由链接原生激活触发 click -->
          <router-link v-slot="{ href, navigate }" :to="item.fullPath" custom>
            <a
              :aria-current="isActive(item) ? 'page' : undefined"
              :class="`${prefixCls}__link`"
              :href="isRegisteredView(item) ? href : undefined"
              @click="onLinkClick($event, item, navigate)"
              @keydown.enter.stop
            >
              {{ getTagTitle(item) }}
            </a>
          </router-link>
          <!-- 固定标签不渲染关闭按钮。Enter/Space 的 keydown 不冒泡到 ContextMenu 触发器
            （其会 preventDefault 并打开菜单），由按钮原生激活触发一次 click -->
          <button
            v-if="!item?.meta?.affix"
            :aria-label="`${t('common.closeTab')}: ${getTagTitle(item)}`"
            :class="`${prefixCls}__close`"
            type="button"
            @click.prevent.stop="closeSelectedTag(item)"
            @keydown.enter.space.stop
          >
            <Icon :size="13" icon="lucide:x" />
          </button>
        </div>
      </ContextMenu>
    </div>
    <!-- “更多”作用于当前页的 tag（activeTag）：当前页没有 tag 时，
      刷新仍刷新当前路由，关闭 / 左侧 / 右侧 / 其它禁用，关闭全部可用 -->
    <ContextMenu :schema="createContextMenu(activeTag, true)" trigger="click">
      <!-- 触发器保持非 button 元素：ElDropdown 已为触发器提供 role=button / tabindex 及 Enter、Space 打开，
        这里补可访问名称 -->
      <span
        :aria-label="t('common.moreTabActions')"
        :title="t('common.moreTabActions')"
        class="v-header-button"
      >
        <Icon :size="16" icon="lucide:chevron-down" />
      </span>
    </ContextMenu>
  </div>
</template>

<style lang="scss" scoped>
$prefix-cls: #{$namespace}-tags-view;

.#{$prefix-cls} {
  display: flex;
  height: 100%;
  align-items: center;
  gap: 4px;

  // 两端以渐隐提示还有内容
  &__list {
    display: flex;
    height: 100%;
    min-width: 0;
    overflow-x: auto;
    align-items: center;
    gap: 0;
    scrollbar-width: none;

    &::-webkit-scrollbar {
      display: none;
    }
  }

  &__item {
    position: relative;
    display: flex;
    flex: none;
    height: 100%;
    font-size: 13px;
    line-height: 30px;
    color: var(--el-text-color-secondary);
    box-sizing: border-box;
    transition: color var(--transition-time-02);

    &:hover {
      color: var(--el-text-color-primary);
    }

    &.is-active {
      font-weight: 600;
      color: var(--el-text-color-primary);

      &::after {
        position: absolute;
        right: 10px;
        bottom: 0;
        left: 10px;
        height: 2px;
        background: var(--el-color-primary);
        border-radius: 2px 2px 0 0;
        content: '';
      }
    }
  }

  &__body {
    display: flex;
    align-items: center;
  }

  &__link {
    max-width: 180px;
    padding: 0 3px 0 10px;
    overflow: hidden;
    color: inherit;
    text-decoration: none;
    text-overflow: ellipsis;
    white-space: nowrap;
    border-radius: var(--app-radius);

    &:focus-visible {
      outline: 2px solid var(--app-focus-color);
      outline-offset: -2px;
    }
  }

  &__item.is-affix &__link {
    padding-right: 10px;
  }

  // 关闭按钮：未悬停时不可见，但仍可 Tab 聚焦；当前标签常显
  &__close {
    display: grid;
    width: 18px;
    height: 18px;
    padding: 0;
    margin-right: 6px;
    color: var(--el-text-color-placeholder);
    cursor: pointer;
    background: transparent;
    border: 0;
    border-radius: 5px;
    opacity: 0;
    place-items: center;

    &:hover,
    &:focus-visible {
      color: var(--el-text-color-primary);
      background: var(--el-fill-color);
      outline: none;
    }
  }

  &__item:hover &__close,
  &__item.is-active &__close,
  &__close:focus-visible {
    opacity: 1;
  }
}
</style>
