<!-- 每日活跃与新增注册人数 -->
<script lang="ts" setup>
import type { EChartsOption } from 'echarts'

import { getUserTrend } from '@/api/im/manager/statistics'

defineOptions({ name: 'ImStatisticsUserTrendChart' })

const days = ref(7)
const loading = ref(false)
const data = ref<Awaited<ReturnType<typeof getUserTrend>>>()

const options = computed<EChartsOption>(() => ({
  tooltip: { trigger: 'axis' },
  legend: { left: 0 },
  grid: { left: 0, right: 8, bottom: 0, top: 40, containLabel: true },
  xAxis: {
    type: 'category',
    data: data.value?.dates ?? [],
    axisLabel: { formatter: (value: string) => value.slice(5, 10) }
  },
  yAxis: { type: 'value', minInterval: 1 },
  series: [
    { name: '活跃用户', type: 'line', data: data.value?.series.active ?? [] },
    { name: '新增注册', type: 'line', data: data.value?.series.register ?? [] }
  ]
}))

/** 加载图表数据 */
async function loadData() {
  loading.value = true
  try {
    data.value = await getUserTrend(days.value)
  } finally {
    loading.value = false
  }
}

/** 初始化 */
onMounted(loadData)
</script>

<template>
  <ElCard v-loading="loading" class="mb-16px" shadow="never">
    <template #header>
      <div class="flex items-center justify-between">
        <span>用户趋势</span>
        <ElSelect v-model="days" class="!w-110px" @change="loadData">
          <ElOption
            v-for="item in [7, 15, 30]"
            :key="item"
            :label="`近 ${item} 天`"
            :value="item"
          />
        </ElSelect>
      </div>
    </template>
    <Echart :options="options" />
  </ElCard>
</template>
