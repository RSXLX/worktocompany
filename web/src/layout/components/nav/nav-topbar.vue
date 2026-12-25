<!-- 顶部导航：公司、全部应用、一级菜单（放不下时横向滚动）、工具与当前用户 -->
<script lang="ts" setup>
import type { NavNode } from './types'

import { HeaderTools } from '@/layout/components/app-header'

import NavLauncher from './nav-launcher.vue'
import NavUser from './nav-user.vue'
import { useNav } from './use-nav'
import WorkspaceTile from './workspace-tile.vue'

defineOptions({ name: 'NavTopbar' })

const { t } = useI18n()
const { rootItems, selectedRootKey, selectRoot } = useNav()

const listRef = ref<HTMLElement>()

/** 滚轮的纵向滚动转为横向 */
function handleWheel(event: WheelEvent) {
  if (listRef.value && !event.deltaX) {
    listRef.value.scrollLeft += event.deltaY
  }
}

/** 选中项滚动到可见位置 */
watch(
  selectedRootKey,
  async () => {
    await nextTick()
    listRef.value
      ?.querySelector('.is-active')
      ?.scrollIntoView({ block: 'nearest', inline: 'nearest' })
  },
  { immediate: true }
)

const getBadge = (node: NavNode) => (node.badge ? Math.min(node.badge, 99) : undefined)
</script>

<template>
  <header class="v-nav-topbar">
    <div class="v-nav-topbar__tile"><WorkspaceTile /></div>
    <NavLauncher />
    <nav
      ref="listRef"
      :aria-label="t('layout.mainNavigation')"
      class="v-nav-topbar__list"
      @wheel.passive="handleWheel"
    >
      <button
        v-for="node in rootItems"
        :key="node.key"
        :aria-pressed="node.key === selectedRootKey"
        :class="{ 'is-active': node.key === selectedRootKey }"
        type="button"
        @click="selectRoot(node)"
      >
        {{ node.title }}
        <span v-if="getBadge(node)">{{ getBadge(node) }}</span>
      </button>
    </nav>
    <HeaderTools search />
    <NavUser class="flex-none" compact placement="bottom-end" />
  </header>
</template>

<style lang="scss" scoped>
.v-nav-topbar {
  display: flex;
  height: 100%;
  padding: 0 12px 0 8px;
  background: var(--left-menu-bg-color);
  box-sizing: border-box;
  align-items: center;
  gap: 8px;

  &__tile {
    width: calc(var(--left-menu-max-width) - 60px);
    flex: none;
  }

  &__list {
    display: flex;
    min-width: 0;
    overflow-x: auto;
    flex: 1;
    align-items: center;
    gap: 2px;
    scrollbar-width: none;

    &::-webkit-scrollbar {
      display: none;
    }

    button {
      display: flex;
      height: 34px;
      padding: 0 12px;
      font: inherit;
      font-size: 14px;
      color: var(--left-menu-text-color);
      white-space: nowrap;
      cursor: pointer;
      background: transparent;
      border: 0;
      border-radius: var(--app-radius);
      flex: none;
      align-items: center;
      gap: 6px;
      transition: background-color var(--transition-time-02);

      &:hover {
        background: var(--left-menu-hover-color);
      }

      &:focus-visible {
        outline: 2px solid var(--app-focus-color);
        outline-offset: -2px;
      }

      &.is-active {
        font-weight: 500;
        color: var(--left-menu-text-active-color);
        background: var(--left-menu-bg-active-color);
        box-shadow: var(--app-shadow-sm);
      }

      span {
        min-width: 18px;
        padding: 0 5px;
        font-size: 11px;
        line-height: 18px;
        color: var(--app-accent-color);
        background: var(--app-accent-tint);
        border-radius: 9px;
        box-sizing: border-box;
      }
    }
  }
}
</style>
