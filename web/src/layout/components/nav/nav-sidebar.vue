<!-- 侧边导航（展开）：公司、搜索、固定入口、按业务分组的菜单、当前用户。手机抽屉同样使用 -->
<script lang="ts" setup>
import { useCommandPalette } from '@/components/command-palette'

import NavTree from './nav-tree.vue'
import NavUser from './nav-user.vue'
import { useNav } from './use-nav'
import WorkspaceTile from './workspace-tile.vue'

defineOptions({ name: 'NavSidebar' })

const { t } = useI18n()
const { groups, pinned, collapsedGroups, toggleGroup, drawerVisible } = useNav()
const { openPalette, shortcut } = useCommandPalette()

function handleSearch() {
  drawerVisible.value = false
  openPalette()
}
</script>

<template>
  <nav :aria-label="t('layout.mainNavigation')" class="v-nav-sidebar">
    <div class="v-nav-sidebar__top">
      <WorkspaceTile />
      <button class="v-nav-sidebar__search" type="button" @click="handleSearch">
        <Icon :size="15" icon="lucide:search" />
        <span>{{ t('nav.search') }}</span>
        <kbd>{{ shortcut }}</kbd>
      </button>
    </div>
    <ElScrollbar class="v-nav-sidebar__body">
      <NavTree :nodes="pinned" />
      <section v-for="group in groups" :key="group.key" class="v-nav-sidebar__group">
        <button
          :aria-expanded="!collapsedGroups.includes(group.key)"
          class="v-nav-sidebar__label"
          type="button"
          @click="toggleGroup(group.key)"
        >
          {{ group.title }}
          <Icon
            :class="{ 'is-collapsed': collapsedGroups.includes(group.key) }"
            :size="13"
            icon="lucide:chevron-down"
          />
        </button>
        <NavTree v-if="!collapsedGroups.includes(group.key)" :nodes="group.roots" />
      </section>
    </ElScrollbar>
    <div class="v-nav-sidebar__bottom">
      <NavUser />
    </div>
  </nav>
</template>

<style lang="scss" scoped>
.v-nav-sidebar {
  display: flex;
  height: 100%;
  flex-direction: column;
  background: var(--left-menu-bg-color);

  &__top {
    display: flex;
    padding: 10px 8px 8px;
    flex-direction: column;
    gap: 8px;
  }

  &__search {
    display: flex;
    height: 34px;
    padding: 0 8px 0 10px;
    margin: 0 2px;
    font: inherit;
    font-size: 13px;
    color: var(--left-menu-muted-color);
    text-align: left;
    cursor: pointer;
    background: var(--left-menu-bg-active-color);
    border: 1px solid var(--layout-border-color);
    border-radius: var(--app-radius);
    align-items: center;
    gap: 8px;
    transition: border-color var(--transition-time-02);

    &:hover {
      border-color: var(--el-border-color-dark);
    }

    &:focus-visible {
      outline: 2px solid var(--app-focus-color);
      outline-offset: -1px;
    }

    span {
      flex: 1;
    }

    kbd {
      padding: 0 5px;
      font-family: inherit;
      font-size: 11px;
      line-height: 18px;
      border: 1px solid var(--layout-border-color);
      border-radius: 5px;
    }
  }

  &__body {
    flex: 1;
    min-height: 0;

    :deep(.#{$elNamespace}-scrollbar__view) {
      padding: 0 10px 16px;
    }
  }

  &__group {
    margin-top: 18px;
  }

  &__label {
    display: flex;
    width: 100%;
    height: 26px;
    padding: 0 10px;
    margin-bottom: 2px;
    font: inherit;
    font-size: 12px;
    font-weight: 500;
    color: var(--left-menu-muted-color);
    cursor: pointer;
    background: transparent;
    border: 0;
    border-radius: var(--app-radius-sm);
    align-items: center;
    gap: 4px;

    .#{$elNamespace}-icon {
      opacity: 0;
      transition:
        opacity var(--transition-time-02),
        transform var(--transition-time-02);

      &.is-collapsed {
        opacity: 1;
        transform: rotate(-90deg);
      }
    }

    &:hover .#{$elNamespace}-icon,
    &:focus-visible .#{$elNamespace}-icon {
      opacity: 1;
    }

    &:focus-visible {
      outline: 2px solid var(--app-focus-color);
      outline-offset: -2px;
    }
  }

  &__bottom {
    padding: 8px;
    border-top: 1px solid var(--layout-border-color);
  }
}
</style>
