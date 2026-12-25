<!-- 单个指标：名称、数值，可带环比与说明；放在 StatGroup 里，或单独作为一张卡片的内容 -->
<script lang="ts" setup>
import type { RouteLocationRaw } from 'vue-router'

defineOptions({ name: 'StatItem' })

const props = withDefaults(
  defineProps<{
    label: string
    value?: number | string | null // 数字按千分位显示；空值显示「—」
    decimals?: number
    prefix?: string
    suffix?: string
    hint?: string // 数值下方的说明，如「共 27 人」
    tooltip?: string // 口径说明
    delta?: number | null // 环比百分比，正数为上升
    deltaLabel?: string // 对比对象，如「较上月」
    inverse?: boolean // 上升是坏事时传 true，如请假人数、逾期数
    to?: RouteLocationRaw // 点击跳转
    active?: boolean // 作为筛选项时的选中状态
    loading?: boolean
  }>(),
  {
    value: undefined,
    decimals: 0,
    prefix: '',
    suffix: '',
    hint: '',
    tooltip: '',
    delta: undefined,
    deltaLabel: '',
    to: undefined
  }
)

const text = computed(() => {
  if (props.value === undefined || props.value === null || props.value === '') {
    return '—'
  }
  if (typeof props.value === 'string') {
    return props.value
  }
  return props.value.toLocaleString('zh-CN', {
    minimumFractionDigits: props.decimals,
    maximumFractionDigits: props.decimals
  })
})

const deltaTone = computed(() => {
  if (!props.delta) {
    return 'flat'
  }
  return props.delta > 0 !== props.inverse ? 'good' : 'bad'
})
</script>

<template>
  <component
    :is="to ? 'RouterLink' : 'div'"
    :class="{ 'is-link': !!to, 'is-active': active }"
    :to="to"
    class="stat-item"
  >
    <span class="stat-item__label">
      {{ label }}
      <ElTooltip v-if="tooltip" :content="tooltip" placement="top">
        <Icon :size="13" icon="lucide:circle-question-mark" />
      </ElTooltip>
    </span>
    <ElSkeleton v-if="loading" :rows="0" animated class="stat-item__skeleton">
      <template #template><ElSkeletonItem variant="h3" /></template>
    </ElSkeleton>
    <strong v-else class="stat-item__value">
      <small v-if="prefix">{{ prefix }}</small>
      {{ text }}
      <small v-if="suffix && text !== '—'">{{ suffix }}</small>
    </strong>
    <span v-if="hint || typeof delta === 'number' || $slots.default" class="stat-item__foot">
      <em v-if="typeof delta === 'number'" :class="`is-${deltaTone}`">
        <Icon
          v-if="delta"
          :icon="delta > 0 ? 'lucide:arrow-up-right' : 'lucide:arrow-down-right'"
          :size="13"
        />
        {{ Math.abs(delta) }}%
      </em>
      <span v-if="deltaLabel && typeof delta === 'number'">{{ deltaLabel }}</span>
      <span v-if="hint">{{ hint }}</span>
      <slot></slot>
    </span>
  </component>
</template>

<style lang="scss" scoped>
.stat-item {
  display: flex;
  min-width: 0;
  padding: 16px 20px;
  color: inherit;
  text-decoration: none;
  flex-direction: column;
  gap: 6px;

  &.is-link {
    transition: background-color 0.12s;

    &:hover {
      background: var(--el-fill-color-lighter);
    }

    &:focus-visible {
      outline: 2px solid var(--app-focus-color);
      outline-offset: -2px;
    }
  }

  &.is-active {
    background: var(--el-fill-color-light);
  }

  &__label {
    display: flex;
    font-size: 13px;
    line-height: 18px;
    color: var(--el-text-color-secondary);
    align-items: center;
    gap: 5px;
  }

  &__value {
    font-size: 26px;
    font-weight: 600;
    line-height: 32px;
    letter-spacing: -0.02em;
    color: var(--el-text-color-primary);
    white-space: nowrap;

    // 行高归零，避免与大号数字基线对齐时撑高整行
    small {
      font-size: 13px;
      font-weight: 400;
      line-height: 0;
      letter-spacing: 0;
      color: var(--el-text-color-secondary);
    }
  }

  &__skeleton {
    width: 88px;
    height: 32px;
    padding: 6px 0;
  }

  &__foot {
    display: flex;
    flex-wrap: wrap;
    font-size: 12px;
    line-height: 18px;
    color: var(--el-text-color-secondary);
    align-items: center;
    gap: 2px 6px;

    em {
      display: inline-flex;
      font-style: normal;
      font-weight: 500;
      align-items: center;
      gap: 2px;

      &.is-good {
        color: var(--el-color-success);
      }

      &.is-bad {
        color: var(--el-color-danger);
      }
    }
  }
}
</style>
