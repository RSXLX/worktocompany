<!-- 内容面板顶栏：侧栏开关与标签页（关闭时为面包屑）、居中的浮岛、工具 -->
<script lang="ts" setup>
import { Breadcrumb } from '@/layout/components/breadcrumb'
import { Island } from '@/layout/components/island'
import { useNav } from '@/layout/components/nav'
import { TagsView } from '@/layout/components/tags-view'
import { useAppStore } from '@/store/modules/app'
import { getRouteTitle } from '@/utils/route-title'

import HeaderTools from './header-tools.vue'

defineOptions({ name: 'AppHeader' })

const { t } = useI18n()
const route = useRoute()
const appStore = useAppStore()
const { drawerVisible } = useNav()

const mobile = computed(() => appStore.getMobile)
const collapse = computed(() => appStore.getCollapse)
const toggleLabel = computed(() =>
  t(mobile.value || collapse.value ? 'layout.expandNavigation' : 'layout.collapseNavigation')
)

/** 手机上打开抽屉，桌面端收起或展开侧栏 */
function toggleNavigation() {
  if (mobile.value) {
    drawerVisible.value = true
  } else {
    appStore.setCollapse(!collapse.value)
  }
}
</script>

<template>
  <header class="v-app-header">
    <div class="v-app-header__left">
      <button
        :aria-expanded="mobile ? drawerVisible : !collapse"
        :aria-label="toggleLabel"
        :title="toggleLabel"
        class="v-header-button"
        type="button"
        @click="toggleNavigation"
      >
        <Icon :icon="mobile ? 'lucide:menu' : 'lucide:panel-left'" :size="17" />
      </button>
      <TagsView v-if="appStore.getTagsView" class="v-app-header__main" />
      <strong v-else-if="mobile" class="v-app-header__main v-app-header__title">
        {{ getRouteTitle(route.meta) }}
      </strong>
      <Breadcrumb v-else class="v-app-header__main" />
    </div>
    <Island />
    <HeaderTools v-if="appStore.getLayout !== 'top'" />
  </header>
</template>

<style lang="scss" scoped>
.v-app-header {
  display: flex;
  height: var(--top-tool-height);
  padding: 0 12px;
  background: var(--top-header-bg-color);
  border-bottom: 1px solid var(--layout-border-color);
  flex: none;
  box-sizing: border-box;
  align-items: center;
  gap: 12px;

  // 左右等宽，浮岛落在正中；放不下时左侧让位
  &__left,
  > :deep(.v-header-tools) {
    display: flex;
    min-width: 0;
    flex: 1 1 0;
    align-items: center;
    gap: 6px;
  }

  > :deep(.v-header-tools) {
    min-width: max-content;
    justify-content: flex-end;
    gap: 2px;
  }

  &__main {
    flex: 1;
    min-width: 0;
  }

  &__title {
    overflow: hidden;
    font-size: 15px;
    font-weight: 600;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}
</style>

<style lang="scss">
// 顶栏图标按钮：顶栏、标签页菜单、消息共用
.v-header-button {
  position: relative;
  display: grid;
  width: 34px;
  height: 34px;
  padding: 0;
  color: var(--top-header-text-color);
  cursor: pointer;
  background: transparent;
  border: 0;
  border-radius: var(--app-radius);
  flex: none;
  place-items: center;
  transition: background-color var(--transition-time-02);

  &:hover {
    background: var(--top-header-hover-color);
  }

  &:focus-visible {
    outline: 2px solid var(--app-focus-color);
    outline-offset: -2px;
  }
}
</style>
