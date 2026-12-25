<!-- 收起状态下的一级项：图标按钮；有下级时弹出菜单，没有下级时提示名称并直接打开 -->
<script lang="ts" setup>
import type { NavNode } from './types'

import { getToneColor } from '@/components/icon-tile'

import NavTree from './nav-tree.vue'
import { useNav } from './use-nav'

defineOptions({ name: 'NavFlyout' })

const props = defineProps<{
  node: NavNode
  active?: boolean
}>()

const { activeKey, getHref, openNode } = useNav()

const visible = ref(false)

// 在弹出的菜单里打开页面后收起
watch(activeKey, () => (visible.value = false))

function handleClick(event: MouseEvent) {
  if (props.node.children.length || event.metaKey || event.ctrlKey || event.shiftKey) {
    return
  }
  event.preventDefault()
  openNode(props.node)
}
</script>

<template>
  <ElPopover
    v-model:visible="visible"
    :hide-after="120"
    :offset="10"
    :show-after="120"
    :show-arrow="false"
    :width="node.children.length ? 232 : 'auto'"
    placement="right-start"
    popper-class="v-nav-flyout-popper"
    trigger="hover"
  >
    <template #reference>
      <component
        :is="node.children.length ? 'button' : 'a'"
        :aria-expanded="node.children.length ? visible : undefined"
        :aria-label="node.title"
        :class="{ 'is-active': active }"
        :href="node.children.length ? undefined : getHref(node)"
        :type="node.children.length ? 'button' : undefined"
        class="v-nav-flyout"
        @click="handleClick"
        @focus="visible = true"
      >
        <Icon
          :icon="node.icon || 'lucide:folder'"
          :size="19"
          :style="{ color: node.tone && getToneColor(node.tone) }"
        />
        <i v-if="node.badge" class="v-nav-flyout__dot"></i>
      </component>
    </template>
    <template v-if="node.children.length">
      <p class="v-nav-flyout__title">{{ node.title }}</p>
      <ElScrollbar max-height="min(560px, 70vh)">
        <NavTree :nodes="node.children" :show-icon="false" />
      </ElScrollbar>
    </template>
    <span v-else class="v-nav-flyout__name">{{ node.title }}</span>
  </ElPopover>
</template>

<style lang="scss" scoped>
.v-nav-flyout {
  position: relative;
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
  transition: background-color var(--transition-time-02);

  &:hover {
    background: var(--left-menu-hover-color);
  }

  &:focus-visible {
    outline: 2px solid var(--app-focus-color);
    outline-offset: -2px;
  }

  &.is-active {
    color: var(--left-menu-text-active-color);
    background: var(--left-menu-bg-active-color);
    box-shadow: var(--app-shadow-sm);
  }

  &__dot {
    position: absolute;
    top: 7px;
    right: 8px;
    width: 7px;
    height: 7px;
    background: var(--app-accent-color);
    border: 1.5px solid var(--left-menu-bg-color);
    border-radius: 50%;
  }

  &__title {
    padding: 4px 10px 6px;
    margin: 0;
    font-size: 12px;
    font-weight: 500;
    color: var(--el-text-color-secondary);
  }

  &__name {
    padding: 0 4px;
    font-size: 13px;
    white-space: nowrap;
  }
}
</style>
