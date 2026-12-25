<!-- 各分类的设备数量 -->
<script lang="ts" setup>
import type { IotStatisticsSummaryRespVO } from '@/api/iot/statistics'
import type { EChartsOption } from 'echarts'

defineOptions({ name: 'DeviceCountCard' })

const props = defineProps<{ statsData: IotStatisticsSummaryRespVO; loading?: boolean }>()

const MAX_SLICES = 6 // 更多的分类合并为「其他」

const list = computed(() => {
  const items = Object.entries(props.statsData.productCategoryDeviceCounts || {})
    .map(([name, value]) => ({ name, value: Number(value) }))
    .sort((a, b) => b.value - a.value)
  if (items.length <= MAX_SLICES) {
    return items
  }
  const rest = items.slice(MAX_SLICES - 1)
  return [
    ...items.slice(0, MAX_SLICES - 1),
    { name: '其他', value: rest.reduce((sum, item) => sum + item.value, 0) }
  ]
})

const options = computed<EChartsOption>(() => ({
  tooltip: { trigger: 'item', formatter: '{b}：{c} 台（{d}%）' },
  legend: { orient: 'vertical', right: '8%', top: 'middle', type: 'scroll' },
  series: [
    {
      type: 'pie',
      radius: ['54%', '82%'],
      center: ['32%', '50%'],
      label: { show: false },
      data: list.value
    }
  ]
}))
</script>

<template>
  <ElCard shadow="never">
    <template #header>设备数量</template>
    <ElSkeleton v-if="loading" :rows="5" animated class="h-240px" />
    <EmptyState v-else-if="!list.length" class="h-240px" compact title="暂无设备" />
    <Echart v-else :height="240" :options="options" />
  </ElCard>
</template>
