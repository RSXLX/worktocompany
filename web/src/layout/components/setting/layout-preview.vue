<!-- 布局示意图 -->
<script lang="ts" setup>
import type { LayoutType } from '@/types/layout'

defineOptions({ name: 'LayoutPreview' })

defineProps<{ layout: LayoutType }>()
</script>

<template>
  <span :class="`is-${layout}`" aria-hidden="true" class="v-layout-preview">
    <i class="is-nav"></i>
    <i class="is-sub"></i>
    <i class="is-main"></i>
  </span>
</template>

<style lang="scss" scoped>
.v-layout-preview {
  display: grid;
  width: 100%;
  height: 56px;
  padding: 4px;
  background: var(--el-fill-color);
  border-radius: 6px;
  box-sizing: border-box;
  gap: 4px;

  i {
    border-radius: 3px;
  }

  .is-nav {
    background: var(--el-text-color-placeholder);
    opacity: 0.6;
  }

  .is-sub {
    background: var(--el-text-color-placeholder);
    opacity: 0.32;
  }

  .is-main {
    background: var(--app-surface-color);
    box-shadow: var(--app-shadow-xs);
  }

  &.is-sidebar {
    grid-template-columns: 1fr 2.6fr;

    .is-sub {
      display: none;
    }
  }

  &.is-dual {
    grid-template-columns: 0.4fr 0.8fr 2.6fr;
  }

  &.is-top {
    grid-template: 'nav nav' 8px 'sub main' 1fr / 1fr 2.6fr;

    .is-nav {
      grid-area: nav;
    }

    .is-sub {
      grid-area: sub;
    }

    .is-main {
      grid-area: main;
    }
  }
}
</style>
