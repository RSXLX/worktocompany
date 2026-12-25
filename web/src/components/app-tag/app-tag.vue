<!-- 分类标签：浅底 + 同色图标与文字；传 button 时可点击，选中为实色 -->
<script lang="ts" setup>
import type { IconTone } from '@/components/icon-tile'

import { getToneColor } from '@/components/icon-tile'

defineOptions({ name: 'AppTag' })

withDefaults(
  defineProps<{
    label?: string
    icon?: string
    tone?: IconTone
    button?: boolean
    active?: boolean
  }>(),
  { label: '', icon: '', tone: 'neutral' }
)
</script>

<template>
  <component
    :is="button ? 'button' : 'span'"
    :aria-pressed="button ? active : undefined"
    :class="{ 'is-button': button, 'is-active': active }"
    :style="{ '--app-tag-color': getToneColor(tone) }"
    :type="button ? 'button' : undefined"
    class="app-tag"
  >
    <Icon v-if="icon" :icon="icon" :size="12" />
    <slot>{{ label }}</slot>
  </component>
</template>

<style lang="scss" scoped>
.app-tag {
  display: inline-flex;
  height: 20px;
  padding: 0 7px;
  font: inherit;
  font-size: 12px;
  font-weight: 500;
  line-height: 20px;
  color: var(--app-tag-color);
  white-space: nowrap;
  background: color-mix(in srgb, var(--app-tag-color) 14%, transparent);
  border: 0;
  border-radius: 6px;
  flex: none;
  align-items: center;
  gap: 4px;

  &.is-button {
    height: 26px;
    padding: 0 10px;
    cursor: pointer;
    border-radius: 8px;
    transition: background-color 0.14s;

    &:hover {
      background: color-mix(in srgb, var(--app-tag-color) 24%, transparent);
    }
  }

  &.is-active,
  &.is-active:hover {
    color: var(--app-surface-color);
    background: var(--app-tag-color);
  }
}
</style>
