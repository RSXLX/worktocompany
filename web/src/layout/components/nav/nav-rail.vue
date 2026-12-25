<!-- 侧边导航（收起）：只显示图标，目录悬停或聚焦时在右侧弹出 -->
<script lang="ts" setup>
import type { NavNode } from './types'

import { useCommandPalette } from '@/components/command-palette'

import NavFlyout from './nav-flyout.vue'
import NavUser from './nav-user.vue'
import { useNav } from './use-nav'
import WorkspaceTile from './workspace-tile.vue'

defineOptions({ name: 'NavRail' })

const { t } = useI18n()
const { groups, pinned, activeKey, activeRootKey } = useNav()
const { openPalette, shortcut } = useCommandPalette()

const isActive = (node: NavNode) => node.key === activeKey.value || node.key === activeRootKey.value
</script>

<template>
  <nav :aria-label="t('layout.mainNavigation')" class="v-nav-rail">
    <div class="v-nav-rail__top">
      <WorkspaceTile compact />
      <ElTooltip :content="`${t('nav.search')} ${shortcut}`" :show-after="200" placement="right">
        <button
          :aria-label="t('nav.search')"
          class="v-nav-rail__search"
          type="button"
          @click="openPalette"
        >
          <Icon icon="lucide:search" />
        </button>
      </ElTooltip>
    </div>
    <ElScrollbar class="v-nav-rail__body">
      <ul>
        <li v-for="node in pinned" :key="node.key">
          <NavFlyout :active="isActive(node)" :node="node" />
        </li>
      </ul>
      <ul v-for="group in groups" :key="group.key">
        <li v-for="node in group.roots" :key="node.key">
          <NavFlyout :active="isActive(node)" :node="node" />
        </li>
      </ul>
    </ElScrollbar>
    <div class="v-nav-rail__bottom">
      <NavUser compact placement="right-end" />
    </div>
  </nav>
</template>

<style lang="scss" scoped>
.v-nav-rail {
  display: flex;
  height: 100%;
  background: var(--left-menu-bg-color);
  flex-direction: column;

  &__top,
  &__bottom {
    display: flex;
    padding: 10px 0 8px;
    align-items: center;
    flex-direction: column;
    gap: 4px;
  }

  &__bottom {
    padding: 8px 0;
    border-top: 1px solid var(--layout-border-color);
  }

  &__search {
    display: grid;
    width: 40px;
    height: 36px;
    padding: 0;
    color: var(--left-menu-text-color);
    cursor: pointer;
    background: transparent;
    border: 0;
    border-radius: var(--app-radius);
    place-items: center;

    &:hover {
      background: var(--left-menu-hover-color);
    }

    &:focus-visible {
      outline: 2px solid var(--app-focus-color);
      outline-offset: -2px;
    }
  }

  &__body {
    flex: 1;
    min-height: 0;

    ul {
      display: flex;
      padding: 8px 0;
      margin: 0;
      list-style: none;
      flex-direction: column;
      align-items: center;
      gap: 2px;
    }

    // 分组之间以短线隔开
    ul + ul::before {
      width: 24px;
      height: 1px;
      margin: 0 0 8px;
      background: var(--layout-border-color);
      content: '';
    }

    ul + ul {
      padding-top: 0;
    }
  }
}
</style>
