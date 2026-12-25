<!--
  应用外壳
    sidebar  侧边导航：全部菜单在左侧，收起后只剩图标
    dual     双栏导航：第一栏一级菜单，第二栏下级菜单，收起后隐藏第二栏
    top      顶部导航：一级菜单在顶部，下级菜单在左侧
  手机上固定为侧边导航，以抽屉展开
-->
<script lang="ts" setup>
import { useEventListener } from '@vueuse/core'

import { Backtop } from '@/components/backtop'
import { CommandPalette } from '@/components/command-palette'
import { AppHeader } from '@/layout/components/app-header'
import { NavColumn, NavDual, NavRail, NavSidebar, NavTopbar, useNav } from '@/layout/components/nav'
import { Setting } from '@/layout/components/setting'
import { LockScreen } from '@/layout/components/user-info'
import { useAppStore } from '@/store/modules/app'

import AppView from './components/app-view.vue'

defineOptions({ name: 'Layout' })

const { t } = useI18n()
const appStore = useAppStore()
const { drawerVisible, selectedRoot } = useNav()

// 是否隐藏全局设置，仅 VITE_HIDE_GLOBAL_SETTING 为 'true' 时隐藏
const hideSetting = import.meta.env.VITE_HIDE_GLOBAL_SETTING === 'true'

const layout = computed(() => appStore.getLayout)
const collapse = computed(() => appStore.getCollapse)
const showColumn = computed(
  () => layout.value !== 'sidebar' && !collapse.value && !!selectedRoot.value?.children.length
)

/** 从手机宽度回到桌面时收起抽屉 */
watch(
  () => appStore.getMobile,
  () => (drawerVisible.value = false)
)

useEventListener(window, 'keydown', (event: KeyboardEvent) => {
  if (event.key === 'Escape') {
    drawerVisible.value = false
  }
})
</script>

<template>
  <section
    :class="[`is-${layout}`, { 'is-mobile': appStore.getMobile }]"
    :style="{ '--app-footer-height': appStore.getFooter ? '44px' : '0px' }"
    class="v-layout"
  >
    <div v-if="layout === 'top'" class="v-layout__topbar"><NavTopbar /></div>
    <div class="v-layout__body">
      <!-- 手机：抽屉与遮罩 -->
      <template v-if="appStore.getMobile">
        <Transition name="v-layout-fade">
          <button
            v-if="drawerVisible"
            :aria-label="t('layout.closeNavigation')"
            class="v-layout__mask"
            type="button"
            @click="drawerVisible = false"
          ></button>
        </Transition>
        <Transition name="v-layout-drawer">
          <aside v-if="drawerVisible" class="v-layout__drawer"><NavSidebar /></aside>
        </Transition>
      </template>
      <!-- 桌面 -->
      <aside
        v-else-if="layout === 'sidebar'"
        :class="{ 'is-collapsed': collapse }"
        class="v-layout__sidebar"
      >
        <NavRail v-if="collapse" />
        <NavSidebar v-else />
      </aside>
      <template v-else>
        <aside v-if="layout === 'dual'" class="v-layout__rail"><NavDual /></aside>
        <aside v-if="showColumn" class="v-layout__column"><NavColumn /></aside>
      </template>

      <main class="v-layout-content">
        <AppHeader />
        <!-- 类名供返回顶部、切换路由时回到顶部使用 -->
        <ElScrollbar class="v-layout-content-scrollbar">
          <AppView />
        </ElScrollbar>
      </main>
    </div>

    <Backtop />
    <CommandPalette />
    <LockScreen />
    <Setting v-if="!hideSetting" />
  </section>
</template>

<style lang="scss" scoped>
.v-layout {
  display: flex;
  width: 100%;
  height: 100%;
  flex-direction: column;
  background: var(--app-canvas-color);

  &__topbar {
    height: var(--layout-topbar-height);
    flex: none;
  }

  &__body {
    display: flex;
    min-height: 0;
    flex: 1;
  }

  &__sidebar,
  &__rail,
  &__column {
    height: 100%;
    overflow: hidden;
    flex: none;
  }

  &__sidebar {
    width: var(--left-menu-max-width);

    &.is-collapsed {
      width: var(--left-menu-min-width);
    }
  }

  &__rail {
    width: var(--layout-rail-width);
  }

  &__column {
    width: var(--layout-column-width);
  }

  &.is-dual &__column {
    border-left: 1px solid var(--layout-border-color);
  }

  // 内容面板：四周留边、圆角；侧栏一侧由侧栏自身留白。
  // 这里不能加 transform、filter、contain，否则页面内的弹窗会以面板而不是窗口定位
  &-content {
    display: flex;
    min-width: 0;
    margin: var(--layout-inset) var(--layout-inset) var(--layout-inset) 0;
    overflow: hidden;
    background: var(--app-panel-color);
    border-radius: var(--layout-panel-radius);
    box-shadow: var(--layout-shadow);
    flex: 1;
    flex-direction: column;
  }

  // 顶部导航多出一行顶栏，内容区高度随之减少
  &.is-top {
    --app-main-height: calc(
      100vh - var(--layout-topbar-height) - var(--top-tool-height) - var(--layout-inset)
    );
  }

  &.is-top &-content {
    margin-top: 0;
    margin-left: var(--layout-inset);
  }

  &.is-top &__column + &-content {
    margin-left: 0;
  }

  &.is-mobile &-content {
    margin: 0;
    box-shadow: none;
  }

  &-content-scrollbar {
    flex: 1;
    min-height: 0;
  }

  &__mask {
    position: fixed;
    inset: 0;
    z-index: 99;
    padding: 0;
    background: var(--el-overlay-color-lighter);
    border: 0;

    &:focus-visible {
      outline: none;
    }
  }

  &__drawer {
    position: fixed;
    inset: 0 auto 0 0;
    z-index: 100;
    width: var(--left-menu-max-width);
    box-shadow: var(--app-shadow-lg);
  }
}

.v-layout-fade-enter-active,
.v-layout-fade-leave-active {
  transition: opacity var(--transition-time-02);
}

.v-layout-fade-enter-from,
.v-layout-fade-leave-to {
  opacity: 0;
}

.v-layout-drawer-enter-active,
.v-layout-drawer-leave-active {
  transition: translate 0.24s cubic-bezier(0.2, 0.8, 0.2, 1);
}

.v-layout-drawer-enter-from,
.v-layout-drawer-leave-to {
  translate: -100% 0;
}

@media (prefers-reduced-motion: reduce) {
  .v-layout-drawer-enter-active,
  .v-layout-drawer-leave-active {
    transition: none;
  }
}
</style>
