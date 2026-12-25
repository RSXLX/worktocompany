<!-- 消息发送数量前 10 名，从上到下递减 -->
<script lang="ts" setup>
import type { ImStatisticsManagerTopSenderRespVO } from '@/api/im/manager/statistics'
import type { EChartsOption } from 'echarts'

import { getTopSenders } from '@/api/im/manager/statistics'

defineOptions({ name: 'ImStatisticsTopSendersChart' })

const loading = ref(false)
const list = ref<ImStatisticsManagerTopSenderRespVO[]>([])

const options = computed<EChartsOption>(() => {
  const sorted = [...list.value].sort((a, b) => a.messageCount - b.messageCount)
  return {
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: 0, right: 40, bottom: 0, top: 0, containLabel: true },
    xAxis: { type: 'value', axisLabel: { show: false }, splitLine: { show: false } },
    yAxis: {
      type: 'category',
      data: sorted.map((item) => item.nickname || `用户 ${item.userId}`),
      axisLine: { show: false },
      axisLabel: { width: 110, overflow: 'truncate' }
    },
    series: [
      {
        name: '消息数',
        type: 'bar',
        barMaxWidth: 14,
        data: sorted.map((item) => item.messageCount),
        label: { show: true, position: 'right' }
      }
    ]
  }
})

/** 加载图表数据 */
async function loadData() {
  loading.value = true
  try {
    list.value = await getTopSenders()
  } finally {
    loading.value = false
  }
}

/** 初始化 */
onMounted(loadData)
</script>

<template>
  <ElCard v-loading="loading" class="mb-16px" shadow="never">
    <template #header>发送最多的 10 人</template>
    <Echart :options="options" />
  </ElCard>
</template>
