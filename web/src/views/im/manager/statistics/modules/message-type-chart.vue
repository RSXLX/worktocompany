<!-- 各类型消息的占比 -->
<script lang="ts" setup>
import type { ImStatisticsManagerMessageTypeRespVO } from '@/api/im/manager/statistics'
import type { EChartsOption } from 'echarts'

import { getMessageTypeDistribution } from '@/api/im/manager/statistics'
import { DICT_TYPE } from '@/utils/constants'
import { getDictLabel } from '@/utils/dict'

defineOptions({ name: 'ImStatisticsMessageTypeChart' })

const loading = ref(false)
const list = ref<ImStatisticsManagerMessageTypeRespVO[]>([])

const MAX_SLICES = 6 // 更多的类型合并为「其他」

const items = computed(() => {
  const sorted = list.value
    .map((item) => ({
      name: getDictLabel(DICT_TYPE.IM_CONTENT_TYPE, item.type) || `未知（${item.type}）`,
      value: item.value
    }))
    .sort((a, b) => b.value - a.value)
  if (sorted.length <= MAX_SLICES) {
    return sorted
  }
  const rest = sorted.slice(MAX_SLICES - 1)
  return [
    ...sorted.slice(0, MAX_SLICES - 1),
    { name: '其他', value: rest.reduce((sum, item) => sum + item.value, 0) }
  ]
})

const options = computed<EChartsOption>(() => ({
  tooltip: { trigger: 'item', formatter: '{b}：{c}（{d}%）' },
  legend: { orient: 'vertical', right: 0, top: 'middle' },
  series: [
    {
      type: 'pie',
      radius: ['48%', '74%'],
      center: ['36%', '50%'],
      label: { show: false },
      data: items.value
    }
  ]
}))

/** 加载图表数据 */
async function loadData() {
  loading.value = true
  try {
    list.value = await getMessageTypeDistribution()
  } finally {
    loading.value = false
  }
}

/** 初始化 */
onMounted(loadData)
</script>

<template>
  <ElCard v-loading="loading" class="mb-16px" shadow="never">
    <template #header>内容类型</template>
    <Echart :options="options" />
  </ElCard>
</template>
