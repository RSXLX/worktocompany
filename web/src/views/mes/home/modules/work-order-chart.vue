<!-- 首页工单状态分布饼图 -->
<script lang="ts" setup>
import type { EChartsOption } from 'echarts'

import type { MesHomeWorkOrderStatusRespVO } from '@/api/mes/home'

import { getWorkOrderStatusDistribution } from '@/api/mes/home'
import { useChartTokens } from '@/hooks/web/useChartTokens'
import { MesProWorkOrderStatusEnum } from '@/utils/constants'

defineOptions({ name: 'HomeWorkOrderChart' })

const tokens = useChartTokens()
const getStatusColor = (status: number) => {
  const { colors, muted } = tokens.value
  return (
    {
      [MesProWorkOrderStatusEnum.PREPARE]: colors[4],
      [MesProWorkOrderStatusEnum.CONFIRMED]: colors[0],
      [MesProWorkOrderStatusEnum.FINISHED]: colors[2]
    }[status] ?? muted
  ) // 已取消及其它
}
const list = ref<MesHomeWorkOrderStatusRespVO[]>([])

const workOrderChartOptions = computed<EChartsOption>(() => ({
  tooltip: { trigger: 'item', formatter: '{b}：{c}（{d}%）' },
  legend: { bottom: 0, type: 'scroll' },
  series: [
    {
      type: 'pie',
      radius: ['44%', '70%'],
      center: ['50%', '44%'],
      label: { formatter: '{b} {c}' },
      data: list.value.map((item) => ({
        name: item.statusName,
        value: item.count,
        itemStyle: { color: getStatusColor(item.status) }
      }))
    }
  ]
}))

/** 加载工单状态分布 */
async function loadData() {
  list.value = await getWorkOrderStatusDistribution()
}

/** 初始化 */
onMounted(loadData)
</script>

<template>
  <ElCard shadow="never" class="h-full">
    <template #header>
      <div class="flex justify-between items-center">
        <span class="text-16px font-600">工单状态分布</span>
      </div>
    </template>
    <Echart :options="workOrderChartOptions" :height="280" />
  </ElCard>
</template>
