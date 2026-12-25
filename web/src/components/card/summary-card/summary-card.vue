<!-- 统计卡片：名称、数值、涨跌；一行多个指标优先用 StatGroup -->
<script lang="ts" setup>
import type { SummaryCardProps } from './types'

defineOptions({ name: 'SummaryCard' })

// percent 不设默认值，未传时不显示涨跌
const props = withDefaults(defineProps<SummaryCardProps>(), {
  title: '',
  tooltip: '',
  icon: '',
  iconColor: '',
  iconBgColor: '',
  prefix: '',
  value: 0,
  decimals: 0
})

const delta = computed(() => (props.percent === undefined ? undefined : Number(props.percent)))
</script>

<template>
  <div class="summary-card">
    <StatItem
      :decimals="decimals"
      :delta="delta"
      :label="title"
      :prefix="prefix"
      :tooltip="tooltip"
      :value="value"
      class="flex-1"
    />
    <span v-if="icon" :class="[iconColor, iconBgColor]" class="summary-card__icon">
      <Icon :icon="icon" :size="17" />
    </span>
  </div>
</template>

<style lang="scss" scoped>
.summary-card {
  display: flex;
  background: var(--app-surface-color);
  border: 1px solid var(--el-border-color-light);
  border-radius: var(--app-radius-lg);

  &__icon {
    display: grid;
    width: 34px;
    height: 34px;
    margin: 16px 16px 0 0;
    border-radius: 9px;
    place-items: center;
    flex: none;
  }
}
</style>
