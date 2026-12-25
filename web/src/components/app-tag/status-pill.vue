<!-- 状态：进行中为带光晕的圆点，其余为胶囊 -->
<script lang="ts">
export type StatusTone = 'run' | 'new' | 'done' | 'wait' | 'danger' | 'idle'

const ICONS: Partial<Record<StatusTone, string>> = {
  new: 'lucide:sparkles',
  done: 'lucide:circle-check',
  wait: 'lucide:hand',
  danger: 'lucide:clock-alert'
}
</script>

<script lang="ts" setup>
defineOptions({ name: 'StatusPill' })

withDefaults(defineProps<{ tone?: StatusTone; label: string; plain?: boolean }>(), { tone: 'idle' })
</script>

<template>
  <span :class="[`is-${tone}`, { 'is-plain': plain }]" class="status-pill">
    <i v-if="tone === 'run'"></i>
    <Icon v-else-if="ICONS[tone] && !plain" :icon="ICONS[tone]!" :size="13" />
    {{ label }}
  </span>
</template>

<style lang="scss" scoped>
.status-pill {
  --status-color: var(--el-text-color-secondary);

  display: inline-flex;
  height: 22px;
  padding: 0 9px 0 7px;
  font-size: 12px;
  font-weight: 500;
  line-height: 22px;
  color: var(--status-color);
  white-space: nowrap;
  background: color-mix(in srgb, var(--status-color) 14%, transparent);
  border-radius: 11px;
  flex: none;
  align-items: center;
  gap: 4px;

  &.is-run {
    --status-color: var(--app-blue-color);

    padding: 0;
    background: none;
    gap: 8px;

    i {
      width: 7px;
      height: 7px;
      background: var(--status-color);
      border-radius: 50%;
      box-shadow: 0 0 0 3px color-mix(in srgb, var(--status-color) 26%, transparent);
    }
  }

  &.is-done {
    --status-color: var(--el-color-success);
  }

  &.is-new {
    --status-color: var(--el-color-success);

    color: var(--app-surface-color);
    background: var(--status-color);
  }

  &.is-wait {
    --status-color: var(--app-accent-color);
  }

  &.is-danger {
    --status-color: var(--el-color-danger);
  }

  &.is-idle {
    padding: 0 9px;
  }

  &.is-plain {
    padding: 0;
    color: var(--status-color);
    background: none;
  }
}
</style>
