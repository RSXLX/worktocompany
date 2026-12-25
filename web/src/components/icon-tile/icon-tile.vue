<!-- 图标底块：浅底 + 同色图标，用于应用入口、文件类型、分类 -->
<script lang="ts" setup>
import type { IconTone } from './tone'

import { getToneColor } from './tone'

defineOptions({ name: 'IconTile' })

const props = withDefaults(
  defineProps<{
    icon: string
    tone?: IconTone
    size?: number
  }>(),
  { tone: 'neutral', size: 36 }
)

const style = computed(() => ({
  '--icon-tile-size': `${props.size}px`,
  '--icon-tile-color': getToneColor(props.tone)
}))
</script>

<template>
  <span :class="`is-${tone}`" :style="style" class="icon-tile">
    <Icon :icon="icon" :size="Math.round(size * 0.5)" />
  </span>
</template>

<style lang="scss" scoped>
.icon-tile {
  display: inline-flex;
  flex: none;
  width: var(--icon-tile-size);
  height: var(--icon-tile-size);
  color: var(--icon-tile-color);
  background: color-mix(in srgb, var(--icon-tile-color) 15%, var(--app-surface-color));
  border-radius: calc(var(--icon-tile-size) * 0.29);
  align-items: center;
  justify-content: center;

  &.is-neutral {
    background: var(--el-fill-color);
  }
}
</style>
