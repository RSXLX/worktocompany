<!-- IoT 首页 -->
<script setup lang="ts">
import type { IotStatisticsSummaryRespVO } from '@/api/iot/statistics'

import { getStatisticsSummary } from '@/api/iot/statistics'

import DeviceCountCard from './modules/device-count-card.vue'
import DeviceMapCard from './modules/device-map-card.vue'
import DeviceStateCountCard from './modules/device-state-count-card.vue'
import MessageTrendCard from './modules/message-trend-card.vue'

defineOptions({ name: 'IotHome' })

const statsData = ref<IotStatisticsSummaryRespVO>({
  productCategoryCount: -1,
  productCount: -1,
  deviceCount: -1,
  deviceMessageCount: -1,
  productCategoryTodayCount: -1,
  productTodayCount: -1,
  deviceTodayCount: -1,
  deviceMessageTodayCount: -1,
  deviceOnlineCount: -1,
  deviceOfflineCount: -1,
  deviceInactiveCount: -1,
  productCategoryDeviceCounts: {}
}) // 统计汇总，-1 表示尚未加载
const loading = ref(true)

/** -1 表示没有取到数据 */
const getHint = (count: number) => (count < 0 ? '' : `今日新增 ${count}`)
const stats = computed(() => {
  const data = statsData.value
  return [
    { label: '产品分类', value: data.productCategoryCount, today: data.productCategoryTodayCount },
    { label: '产品', value: data.productCount, today: data.productTodayCount },
    { label: '设备', value: data.deviceCount, today: data.deviceTodayCount },
    { label: '设备消息', value: data.deviceMessageCount, today: data.deviceMessageTodayCount }
  ].map(({ label, value, today }) => ({
    label,
    value: value < 0 ? undefined : value,
    hint: getHint(today)
  }))
})

/** 加载统计汇总 */
async function getStats() {
  loading.value = true
  try {
    statsData.value = await getStatisticsSummary()
  } finally {
    loading.value = false
  }
}

/** 初始化 */
onMounted(getStats)
</script>

<template>
  <!-- 第一行：汇总 -->
  <StatGroup class="mb-4">
    <StatItem v-for="item in stats" :key="item.label" :loading="loading" v-bind="item" />
  </StatGroup>

  <!-- 第二行：图表行 -->
  <ElRow :gutter="16" class="mb-4">
    <ElCol :md="12" :span="24">
      <DeviceCountCard :statsData="statsData" :loading="loading" />
    </ElCol>
    <ElCol :md="12" :span="24">
      <DeviceStateCountCard :statsData="statsData" :loading="loading" />
    </ElCol>
  </ElRow>

  <!-- 第三行：消息统计行 -->
  <ElRow class="mb-4">
    <ElCol :span="24">
      <MessageTrendCard />
    </ElCol>
  </ElRow>

  <!-- 第四行：设备分布地图 -->
  <ElRow>
    <ElCol :span="24">
      <DeviceMapCard />
    </ElCol>
  </ElRow>
</template>
