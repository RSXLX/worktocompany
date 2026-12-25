<!-- 一组指标：同一张卡片，指标之间用细线分开；子项用 StatItem，放不下时自动换行 -->
<script lang="ts" setup>
defineOptions({ name: 'StatGroup' })

withDefaults(
  defineProps<{
    minWidth?: number // 每项的最小宽度，决定一行放几个
  }>(),
  { minWidth: 168 }
)
</script>

<template>
  <div :style="{ '--stat-min-width': `${minWidth}px` }" class="stat-group">
    <slot></slot>
  </div>
</template>

<style lang="scss" scoped>
.stat-group {
  display: grid;
  overflow: hidden;
  background: var(--app-surface-color);
  border: 1px solid var(--el-border-color-light);
  border-radius: var(--app-radius-lg);
  grid-template-columns: repeat(auto-fit, minmax(min(var(--stat-min-width), 50%), 1fr));

  // 每项画右、下两条线，最外侧的线被容器裁掉
  > :deep(*) {
    box-shadow:
      1px 0 0 var(--el-border-color-lighter),
      0 1px 0 var(--el-border-color-lighter);
  }
}
</style>
