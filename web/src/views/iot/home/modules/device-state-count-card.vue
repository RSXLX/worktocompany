<!-- 设备状态：在线、离线、待激活各占多少 -->
<script lang="ts" setup>
import type { IotStatisticsSummaryRespVO } from '@/api/iot/statistics'
import type { EChartsOption } from 'echarts'

import { useChartTokens } from '@/hooks/web/useChartTokens'

defineOptions({ name: 'DeviceStateCountCard' })

const props = defineProps<{ statsData: IotStatisticsSummaryRespVO; loading?: boolean }>()

const tokens = useChartTokens()

const hasData = computed(() => props.statsData.deviceCount > 0)

const gauges = computed(() => {
  const { deviceOnlineCount, deviceOfflineCount, deviceInactiveCount } = props.statsData
  const [blue, rust, teal] = tokens.value.colors
  return [
    { label: '在线', value: deviceOnlineCount, color: teal },
    { label: '离线', value: deviceOfflineCount, color: rust },
    { label: '待激活', value: deviceInactiveCount, color: blue }
  ].map((item) => ({ ...item, options: getOptions(item.value, item.color) }))
})

/** 圆环：已占的部分用颜色，其余为浅底 */
function getOptions(value: number, color: string): EChartsOption {
  return {
    series: [
      {
        type: 'gauge',
        startAngle: 90,
        endAngle: -270,
        min: 0,
        max: props.statsData.deviceCount,
        radius: '92%',
        progress: { show: true, width: 11, roundCap: true, itemStyle: { color } },
        axisLine: { roundCap: true, lineStyle: { width: 11, color: [[1, tokens.value.fill]] } },
        axisTick: { show: false },
        splitLine: { show: false },
        axisLabel: { show: false },
        pointer: { show: false },
        anchor: { show: false },
        title: { show: false },
        detail: { fontSize: 24, offsetCenter: [0, 0] },
        data: [{ value }]
      }
    ]
  }
}
</script>

<template>
  <ElCard shadow="never">
    <template #header>设备状态</template>
    <ElSkeleton v-if="loading" :rows="5" animated class="h-240px" />
    <EmptyState v-else-if="!hasData" class="h-240px" compact title="暂无设备" />
    <div v-else class="grid grid-cols-3 h-240px content-center">
      <div v-for="item in gauges" :key="item.label" class="grid min-w-0 gap-10px text-center">
        <Echart :height="140" :options="item.options" />
        <span class="text-13px text-[var(--el-text-color-secondary)]">{{ item.label }}</span>
      </div>
    </div>
  </ElCard>
</template>
