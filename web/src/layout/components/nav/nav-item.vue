<!-- 导航的一行：目录是可展开的按钮，页面是链接（可在新标签页打开） -->
<script lang="ts" setup>
import type { NavNode } from './types'

import { getToneColor } from '@/components/icon-tile'

import { useNav } from './use-nav'

defineOptions({ name: 'NavItem' })

const props = defineProps<{
  node: NavNode
  active?: boolean // 页面：当前页；目录：当前页在其中且未展开
  expanded?: boolean
  showIcon?: boolean
}>()

const emit = defineEmits<{ toggle: [] }>()

const { getHref, openNode } = useNav()

const badge = computed(() => {
  const count = props.node.badge ?? 0
  return count > 99 ? '99+' : count || ''
})

const iconStyle = computed(() => ({
  color: props.node.tone ? getToneColor(props.node.tone) : undefined
}))

/** 普通点击在应用内跳转；带修饰键时交给浏览器 */
function handleClick(event: MouseEvent) {
  if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
    return
  }
  event.preventDefault()
  openNode(props.node)
}
</script>

<template>
  <button
    v-if="node.children.length"
    :aria-expanded="expanded"
    :class="{ 'has-active': active }"
    :title="node.title"
    class="v-nav-item"
    type="button"
    @click="emit('toggle')"
  >
    <Icon
      v-if="showIcon"
      :icon="node.icon || 'lucide:folder'"
      :size="17"
      :style="iconStyle"
      class="v-nav-item__icon"
    />
    <span class="v-nav-item__title">{{ node.title }}</span>
    <Icon
      :class="{ 'is-expanded': expanded }"
      :size="14"
      class="v-nav-item__arrow"
      icon="lucide:chevron-right"
    />
  </button>
  <a
    v-else
    :aria-current="active ? 'page' : undefined"
    :class="{ 'is-active': active }"
    :href="getHref(node)"
    :title="node.title"
    class="v-nav-item"
    @click="handleClick"
  >
    <Icon
      v-if="showIcon"
      :icon="node.icon || 'lucide:file'"
      :size="17"
      :style="iconStyle"
      class="v-nav-item__icon"
    />
    <span class="v-nav-item__title">{{ node.title }}</span>
    <Icon v-if="node.link" :size="14" class="v-nav-item__arrow" icon="lucide:arrow-up-right" />
    <span v-if="badge" class="v-nav-item__badge">{{ badge }}</span>
  </a>
</template>

<style lang="scss" scoped>
.v-nav-item {
  display: flex;
  width: 100%;
  height: 36px;
  padding: 0 11px;
  font: inherit;
  font-size: 14px;
  color: var(--left-menu-text-color);
  text-align: left;
  text-decoration: none;
  cursor: pointer;
  background: transparent;
  border: 0;
  border-radius: 10px;
  box-sizing: border-box;
  align-items: center;
  gap: 11px;
  transition: background-color var(--transition-time-02);

  &:hover {
    background: var(--left-menu-hover-color);
  }

  &:focus-visible {
    outline: 2px solid var(--app-focus-color);
    outline-offset: -2px;
  }

  &.has-active {
    font-weight: 500;
    color: var(--left-menu-text-active-color);
  }

  &.is-active {
    font-weight: 500;
    color: var(--left-menu-text-active-color);
    background: var(--left-menu-bg-active-color);
    box-shadow: var(--app-shadow-sm);
  }

  &__icon {
    flex: none;
  }

  &__title {
    flex: 1;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &__arrow {
    flex: none;
    color: var(--left-menu-muted-color);
    transition: transform var(--transition-time-02);

    &.is-expanded {
      transform: rotate(90deg);
    }
  }

  &__badge {
    min-width: 18px;
    padding: 0 5px;
    font-size: 11px;
    font-weight: 500;
    font-variant-numeric: tabular-nums;
    line-height: 18px;
    color: var(--app-accent-color);
    text-align: center;
    background: var(--app-accent-tint);
    border-radius: 9px;
    box-sizing: border-box;
  }
}

@media (width < 768px) {
  .v-nav-item {
    height: 40px;
  }
}
</style>
