<script lang="ts" setup>
import type { EChartsOption } from 'echarts'

import type {
  CrmStatisticsBusinessSummaryByStatusRespVO,
  CrmStatisticsFunnelReqVO
} from '@/api/crm/statistics/funnel'

import { getBusinessSummaryByStatus } from '@/api/crm/statistics/funnel'
import { useChartTokens } from '@/hooks/web/useChartTokens'
import { formatYuan, yuanFormatter } from '@/utils'

defineOptions({ name: 'FunnelBusiness' })

const props = defineProps<{ queryParams: CrmStatisticsFunnelReqVO }>()

const chart = useChartTokens()
const active = ref(true) // 是否为阶段视角
const loading = ref(false)
const list = ref<CrmStatisticsBusinessSummaryByStatusRespVO[]>([])

const echartsOption = reactive<EChartsOption>({
  tooltip: {
    trigger: 'item',
    formatter: (params: any) => {
      const data = params.data || {}
      return [
        data.statusName || params.name,
        `商机数：${data.businessCount || 0} 个`,
        `商机金额：${formatYuan(data.totalPrice || 0)} 元`,
        `赢单率：${data.statusPercent || 0}%`
      ].join('<br/>')
    }
  },
  legend: { show: false },
  grid: { left: 8, right: 96, top: 8, bottom: 8, containLabel: true },
  xAxis: { type: 'value', show: false },
  yAxis: {
    type: 'category',
    inverse: true, // 阶段从上到下
    axisLine: { show: false },
    axisTick: { show: false },
    data: []
  },
  series: [
    {
      name: '销售漏斗',
      type: 'bar',
      barMaxWidth: 24,
      showBackground: true,
      label: {
        show: true,
        position: 'right',
        formatter: ({ data }: any) =>
          active.value ? `${data.businessCount || 0} 个` : `${formatYuan(data.totalPrice || 0)} 元`
      },
      data: []
    }
  ]
}) as EChartsOption // 销售漏斗

const isEmpty = computed(() => !list.value.some((item) => item.businessCount)) // 所选条件下没有商机

/** 切换漏斗视角：阶段数量或金额 */
async function handleActive(val: boolean) {
  active.value = val
  fillChart(list.value)
}

/** 填充漏斗图 */
function fillChart(data: CrmStatisticsBusinessSummaryByStatusRespVO[]) {
  if (!echartsOption.series || !echartsOption.series[0]) {
    return
  }
  const names = data.map((item) => item.statusName)
  const chartData = data.map((item) => ({
    itemStyle: { color: chart.value.colors[0], borderRadius: 4 },
    value: active.value ? Number(item.businessCount || 0) : Number(item.totalPrice || 0),
    statusName: item.statusName,
    statusPercent: item.statusPercent,
    businessCount: item.businessCount,
    totalPrice: item.totalPrice
  }))
  // 不同商机组会有同名阶段，用序号做类目，标签再换回名称
  echartsOption.yAxis = {
    ...echartsOption.yAxis,
    data: names.map((_, index) => String(index)),
    axisLabel: { formatter: (value: string) => names[Number(value)] || '' }
  } as EChartsOption['yAxis']
  const series = echartsOption.series[0]
  series.backgroundStyle = { color: chart.value.fill, borderRadius: 4 }
  series.data = chartData
}

/** 加载统计数据 */
async function loadData() {
  loading.value = true
  try {
    list.value = await getBusinessSummaryByStatus(props.queryParams)
    fillChart(list.value)
  } finally {
    loading.value = false
  }
}

/** 初始化 */
onMounted(loadData)

defineExpose({ loadData })
</script>

<template>
  <ElCard shadow="never">
    <template #header>
      <div class="flex items-center justify-between">
        <span>销售漏斗</span>
        <ElRadioGroup :model-value="active" size="small" @change="handleActive($event as boolean)">
          <ElRadioButton :value="true">按商机数</ElRadioButton>
          <ElRadioButton :value="false">按金额</ElRadioButton>
        </ElRadioGroup>
      </div>
    </template>
    <ElSkeleton :loading="loading" animated>
      <EmptyState v-if="isEmpty" description="换个时间范围或部门试试" title="没有商机" />
      <Echart v-else :height="Math.max(240, list.length * 40)" :options="echartsOption" />
    </ElSkeleton>
  </ElCard>

  <!-- 统计列表 -->
  <ElCard class="mt-16px" shadow="never">
    <ElTable v-loading="loading" :data="list">
      <ElTableColumn align="center" label="序号" type="index" width="80" />
      <ElTableColumn align="center" label="阶段" prop="statusName" min-width="160" />
      <ElTableColumn align="center" label="赢单率" prop="statusPercent" min-width="120">
        <template #default="{ row }">{{ row.statusPercent || 0 }}%</template>
      </ElTableColumn>
      <ElTableColumn align="center" label="商机数" min-width="200" prop="businessCount" />
      <ElTableColumn
        align="right"
        label="商机总金额(元)"
        min-width="200"
        prop="totalPrice"
        :formatter="yuanFormatter"
      />
    </ElTable>
  </ElCard>
</template>
