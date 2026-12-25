<!-- 不同人数区间的群组数量 -->
<script lang="ts" setup>
import type { ImStatisticsManagerGroupSizeRespVO } from '@/api/im/manager/statistics'
import type { EChartsOption } from 'echarts'

import { getGroupSizeDistribution } from '@/api/im/manager/statistics'

defineOptions({ name: 'ImStatisticsGroupSizeChart' })

const loading = ref(false)
const list = ref<ImStatisticsManagerGroupSizeRespVO[]>([])

const options = computed<EChartsOption>(() => ({
  tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
  grid: { left: 0, right: 0, bottom: 0, top: 12, containLabel: true },
  xAxis: { type: 'category', data: list.value.map((item) => item.range) },
  yAxis: { type: 'value', minInterval: 1 },
  series: [
    { name: '群组数', type: 'bar', barMaxWidth: 24, data: list.value.map((item) => item.count) }
  ]
}))

/** 加载图表数据 */
async function loadData() {
  loading.value = true
  try {
    list.value = await getGroupSizeDistribution()
  } finally {
    loading.value = false
  }
}

/** 初始化 */
onMounted(loadData)
</script>

<template>
  <ElCard v-loading="loading" class="mb-16px" shadow="never">
    <template #header>群规模</template>
    <Echart :options="options" />
  </ElCard>
</template>
