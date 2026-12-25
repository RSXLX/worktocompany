<!-- 全部应用：按业务分组列出一级菜单 -->
<script lang="ts" setup>
import type { NavNode } from './types'

import { getToneColor } from '@/components/icon-tile'
import { useNav } from './use-nav'

defineOptions({ name: 'NavLauncher' })

const { t } = useI18n()
const { groups, selectedRootKey, selectRoot } = useNav()

const visible = ref(false)

function handleSelect(node: NavNode) {
  visible.value = false
  selectRoot(node)
}
</script>

<template>
  <ElPopover
    v-model:visible="visible"
    :show-arrow="false"
    :width="560"
    placement="bottom-start"
    trigger="click"
  >
    <template #reference>
      <button
        :aria-label="t('nav.allApps')"
        :title="t('nav.allApps')"
        class="v-nav-launcher"
        type="button"
      >
        <Icon :size="17" icon="lucide:layout-grid" />
      </button>
    </template>
    <div class="v-nav-launcher__panel">
      <section v-for="group in groups" :key="group.key">
        <h3>{{ group.title }}</h3>
        <button
          v-for="node in group.roots"
          :key="node.key"
          :class="{ 'is-active': node.key === selectedRootKey }"
          type="button"
          @click="handleSelect(node)"
        >
          <Icon
            :icon="node.icon || 'lucide:folder'"
            :size="17"
            :style="{ color: node.tone && getToneColor(node.tone) }"
          />
          <span>{{ node.title }}</span>
        </button>
      </section>
    </div>
  </ElPopover>
</template>

<style lang="scss" scoped>
.v-nav-launcher {
  display: grid;
  width: 34px;
  height: 34px;
  padding: 0;
  color: var(--left-menu-text-color);
  cursor: pointer;
  background: transparent;
  border: 0;
  border-radius: var(--app-radius);
  flex: none;
  place-items: center;

  &:hover {
    background: var(--left-menu-hover-color);
  }

  &:focus-visible {
    outline: 2px solid var(--app-focus-color);
    outline-offset: -2px;
  }

  &__panel {
    display: grid;
    padding: 6px;
    grid-template-columns: repeat(3, 1fr);
    gap: 14px 12px;

    h3 {
      padding: 0 8px;
      margin: 0 0 4px;
      font-size: 12px;
      font-weight: 500;
      line-height: 24px;
      color: var(--el-text-color-secondary);
    }

    button {
      display: flex;
      width: 100%;
      height: 34px;
      padding: 0 8px;
      font: inherit;
      font-size: 14px;
      color: var(--el-text-color-primary);
      text-align: left;
      cursor: pointer;
      background: transparent;
      border: 0;
      border-radius: var(--app-radius);
      align-items: center;
      gap: 10px;

      &:hover,
      &:focus-visible,
      &.is-active {
        background: var(--el-fill-color-light);
        outline: none;
      }

      span {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
    }
  }
}
</style>
