<!-- 当前一级菜单的下级：双栏导航的第二栏、顶部导航的侧栏 -->
<script lang="ts" setup>
import NavTree from './nav-tree.vue'
import { useNav } from './use-nav'

defineOptions({ name: 'NavColumn' })

const { selectedRoot } = useNav()
</script>

<template>
  <nav v-if="selectedRoot" :aria-label="selectedRoot.title" class="v-nav-column">
    <h2>{{ selectedRoot.title }}</h2>
    <ElScrollbar class="v-nav-column__body">
      <NavTree :key="selectedRoot.key" :nodes="selectedRoot.children" />
    </ElScrollbar>
  </nav>
</template>

<style lang="scss" scoped>
.v-nav-column {
  display: flex;
  height: 100%;
  background: var(--left-menu-bg-color);
  flex-direction: column;

  h2 {
    flex: none;
    height: 44px;
    padding: 10px 20px 0;
    margin: 0;
    overflow: hidden;
    font-size: 15px;
    font-weight: 600;
    line-height: 34px;
    color: var(--left-menu-text-active-color);
    text-overflow: ellipsis;
    white-space: nowrap;
    box-sizing: content-box;
  }

  &__body {
    flex: 1;
    min-height: 0;

    :deep(.#{$elNamespace}-scrollbar__view) {
      padding: 4px 10px 16px;
    }
  }
}
</style>
