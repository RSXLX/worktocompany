<!-- 构成：一根分段条加图例，表示一个整体分成几部分，替代 2 ~ 6 项的饼图 -->
<script lang="ts" setup>
import type { SegmentBarItem } from './types'

defineOptions({ name: 'SegmentBar' })

const props = withDefaults(
  defineProps<{
    items: SegmentBarItem[]
    unit?: string
    legend?: boolean
  }>(),
  { unit: '', legend: true }
)

const total = computed(() => props.items.reduce((sum, item) => sum + (item.value || 0), 0))

const segments = computed(() =>
  props.items.map((item, index) => ({
    ...item,
    color: item.color ?? `var(--app-chart-${(index % 6) + 1})`,
    percent: total.value ? Math.round((item.value / total.value) * 100) : 0
  }))
)
</script>

<template>
  <div class="segment-bar">
    <div
      :aria-label="segments.map((item) => `${item.name} ${item.value}${unit}`).join('，')"
      class="segment-bar__track"
      role="img"
    >
      <template v-for="item in segments" :key="item.name">
        <ElTooltip
          v-if="item.value > 0"
          :content="`${item.name} ${item.value.toLocaleString('zh-CN')}${unit} · ${item.percent}%`"
          placement="top"
        >
          <i :style="{ flexGrow: item.value, background: item.color }"></i>
        </ElTooltip>
      </template>
    </div>
    <ul v-if="legend">
      <li v-for="item in segments" :key="item.name">
        <i :style="{ background: item.color }"></i>
        <span>{{ item.name }}</span>
        <strong>{{ item.value.toLocaleString('zh-CN') }}</strong>
      </li>
    </ul>
  </div>
</template>

<style lang="scss" scoped>
.segment-bar {
  &__track {
    display: flex;
    height: 8px;
    overflow: hidden;
    background: var(--el-fill-color);
    border-radius: 4px;
    gap: 2px;

    i {
      min-width: 3px;
      flex-basis: 0;
    }
  }

  ul {
    display: flex;
    flex-wrap: wrap;
    padding: 0;
    margin: 12px 0 0;
    list-style: none;
    gap: 6px 18px;
  }

  li {
    display: inline-flex;
    font-size: 13px;
    line-height: 20px;
    color: var(--el-text-color-secondary);
    align-items: center;
    gap: 6px;

    i {
      width: 8px;
      height: 8px;
      border-radius: 50%;
    }

    strong {
      font-variant-numeric: tabular-nums;
      font-weight: 500;
      color: var(--el-text-color-primary);
    }
  }
}
</style>
