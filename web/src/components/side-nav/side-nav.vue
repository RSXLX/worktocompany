<!-- 页面内的竖向导航：邮箱文件夹、知识库分类、设置分组等 -->
<script lang="ts" setup>
import type { SideNavItem } from './types'

defineOptions({ name: 'SideNav' })

defineProps<{
  items: SideNavItem[]
  title?: string
}>()

const active = defineModel<string | number>()

const emit = defineEmits<{
  select: [item: SideNavItem]
}>()

function handleSelect(item: SideNavItem) {
  active.value = item.key
  emit('select', item)
}
</script>

<template>
  <nav :aria-label="title" class="side-nav">
    <div v-if="title || $slots.extra" class="side-nav__title">
      <span>{{ title }}</span>
      <slot name="extra"></slot>
    </div>
    <button
      v-for="item in items"
      :key="item.key"
      :aria-current="active === item.key ? 'true' : undefined"
      :class="{ 'is-active': active === item.key }"
      class="side-nav__item"
      type="button"
      @click="handleSelect(item)"
    >
      <i v-if="item.color" :style="{ background: item.color }"></i>
      <Icon v-else-if="item.icon" :icon="item.icon" />
      <span>{{ item.label }}</span>
      <em v-if="item.count" :class="{ 'is-accent': item.accent }">{{ item.count }}</em>
      <slot :item="item" name="suffix"></slot>
    </button>
  </nav>
</template>

<style lang="scss" scoped>
.side-nav {
  display: grid;
  gap: 1px;

  &__title {
    display: flex;
    min-height: 28px;
    padding: 0 10px;
    font-size: 12px;
    font-weight: 500;
    color: var(--el-text-color-secondary);
    align-items: center;
    justify-content: space-between;
  }

  &__item {
    display: flex;
    width: 100%;
    height: 34px;
    min-width: 0;
    padding: 0 10px;
    font: inherit;
    font-size: 14px;
    color: var(--el-text-color-regular);
    text-align: left;
    cursor: pointer;
    background: transparent;
    border: 0;
    border-radius: var(--app-radius);
    align-items: center;
    gap: 9px;

    &:hover {
      background: var(--el-fill-color-light);
    }

    &:focus-visible {
      outline: 2px solid var(--app-focus-color);
      outline-offset: -2px;
    }

    &.is-active {
      font-weight: 500;
      color: var(--el-text-color-primary);
      background: var(--el-fill-color);
    }

    > i {
      width: 8px;
      height: 8px;
      margin: 0 4px;
      border-radius: 50%;
      flex: none;
    }

    > span {
      min-width: 0;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      flex: 1;
    }

    > em {
      font-size: 12px;
      font-style: normal;
      font-variant-numeric: tabular-nums;
      color: var(--el-text-color-secondary);

      &.is-accent {
        font-weight: 500;
        color: var(--app-accent-color);
      }
    }
  }
}
</style>
