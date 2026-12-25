<!-- 双栏导航的第一栏：一级菜单，图标在上、名称在下；下级菜单在第二栏（nav-column） -->
<script lang="ts" setup>
import { getToneColor } from '@/components/icon-tile'
import { useCommandPalette } from '@/components/command-palette'

import NavUser from './nav-user.vue'
import { useNav } from './use-nav'
import WorkspaceTile from './workspace-tile.vue'

defineOptions({ name: 'NavDual' })

const { t } = useI18n()
const { rootItems, selectedRootKey, selectRoot } = useNav()
const { openPalette, shortcut } = useCommandPalette()
</script>

<template>
  <nav :aria-label="t('layout.mainNavigation')" class="v-nav-dual">
    <div class="v-nav-dual__top">
      <WorkspaceTile compact />
    </div>
    <ElScrollbar class="v-nav-dual__body">
      <ul>
        <li>
          <button
            :title="`${t('nav.search')} ${shortcut}`"
            class="v-nav-dual__item"
            type="button"
            @click="openPalette"
          >
            <Icon :size="18" icon="lucide:search" />
            <span>{{ t('nav.search') }}</span>
          </button>
        </li>
        <li v-for="node in rootItems" :key="node.key">
          <button
            :aria-pressed="node.key === selectedRootKey"
            :class="{ 'is-active': node.key === selectedRootKey }"
            :title="node.title"
            class="v-nav-dual__item"
            type="button"
            @click="selectRoot(node)"
          >
            <Icon
              :icon="node.icon || 'lucide:folder'"
              :size="19"
              :style="{ color: node.tone && getToneColor(node.tone) }"
            />
            <span>{{ node.title }}</span>
            <span v-if="node.badge" class="v-nav-dual__dot"></span>
          </button>
        </li>
      </ul>
    </ElScrollbar>
    <div class="v-nav-dual__bottom">
      <NavUser compact placement="right-end" />
    </div>
  </nav>
</template>

<style lang="scss" scoped>
.v-nav-dual {
  display: flex;
  height: 100%;
  background: var(--left-menu-bg-color);
  flex-direction: column;

  &__top,
  &__bottom {
    display: flex;
    padding: 10px 0 6px;
    justify-content: center;
  }

  &__bottom {
    padding: 8px 0;
    border-top: 1px solid var(--layout-border-color);
  }

  &__body {
    flex: 1;
    min-height: 0;

    ul {
      display: flex;
      padding: 0 6px 12px;
      margin: 0;
      list-style: none;
      flex-direction: column;
      gap: 2px;
    }
  }

  &__item {
    position: relative;
    display: flex;
    width: 100%;
    height: 50px;
    padding: 0 2px;
    font: inherit;
    font-size: 11px;
    line-height: 1.2;
    color: var(--left-menu-text-color);
    cursor: pointer;
    background: transparent;
    border: 0;
    border-radius: 10px;
    align-items: center;
    justify-content: center;
    flex-direction: column;
    gap: 5px;
    transition: background-color var(--transition-time-02);

    > span:not(.v-nav-dual__dot) {
      width: 100%;
      overflow: hidden;
      text-align: center;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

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
  }

  &__dot {
    position: absolute;
    top: 7px;
    left: calc(50% + 8px);
    width: 7px;
    height: 7px;
    background: var(--app-accent-color);
    border: 1.5px solid var(--left-menu-bg-color);
    border-radius: 50%;
  }
}
</style>
