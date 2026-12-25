<!-- 排行：名称、数值与同一色的长度条，替代横向柱状图与排行表 -->
<script lang="ts" setup>
import type { BarListItem } from './types'

defineOptions({ name: 'BarList' })

const props = withDefaults(
  defineProps<{
    items: BarListItem[]
    ranked?: boolean // 显示名次
    unit?: string
    decimals?: number
    limit?: number // 只显示前几名
  }>(),
  { unit: '', decimals: 0, limit: 10 }
)

const rows = computed(() => props.items.slice(0, props.limit))
const max = computed(() => Math.max(...rows.value.map((item) => Math.abs(item.value)), 1))

const format = (value: number) =>
  value.toLocaleString('zh-CN', {
    minimumFractionDigits: props.decimals,
    maximumFractionDigits: props.decimals
  }) + (props.unit ? ` ${props.unit}` : '')
</script>

<template>
  <ol v-if="rows.length" class="bar-list">
    <li v-for="(item, index) in rows" :key="`${item.name}-${index}`">
      <span v-if="ranked" class="bar-list__rank">{{ index + 1 }}</span>
      <UserAvatar
        v-if="item.avatar !== undefined"
        :name="item.name"
        :size="24"
        :src="item.avatar"
      />
      <span class="bar-list__name" :title="item.name">
        {{ item.name }}<small v-if="item.sub">{{ item.sub }}</small>
      </span>
      <span class="bar-list__value">{{ format(item.value) }}</span>
      <span class="bar-list__track">
        <i :style="{ width: `${(Math.abs(item.value) / max) * 100}%` }"></i>
      </span>
    </li>
  </ol>
  <EmptyState v-else compact icon="lucide:chart-bar" />
</template>

<style lang="scss" scoped>
.bar-list {
  display: grid;
  padding: 0;
  margin: 0;
  list-style: none;
  gap: 12px;

  li {
    display: flex;
    flex-wrap: wrap;
    font-size: 13px;
    line-height: 20px;
    align-items: center;
    gap: 6px 8px;
  }

  &__rank {
    width: 16px;
    font-variant-numeric: tabular-nums;
    color: var(--el-text-color-secondary);
  }

  &__name {
    min-width: 0;
    overflow: hidden;
    color: var(--el-text-color-primary);
    text-overflow: ellipsis;
    white-space: nowrap;
    flex: 1;

    small {
      margin-left: 6px;
      font-size: 12px;
      color: var(--el-text-color-secondary);
    }
  }

  &__value {
    font-variant-numeric: tabular-nums;
    font-weight: 500;
    color: var(--el-text-color-primary);
  }

  &__track {
    display: block;
    width: 100%;
    height: 6px;
    background: var(--el-fill-color);
    border-radius: 3px;

    i {
      display: block;
      height: 100%;
      min-width: 2px;
      background: var(--app-chart-1);
      border-radius: 3px;
    }
  }
}
</style>
