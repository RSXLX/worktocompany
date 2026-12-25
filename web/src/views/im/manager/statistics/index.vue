<!-- IM 数据看板页 -->
<script lang="ts" setup>
import type { ImStatisticsManagerOverviewRespVO } from '@/api/im/manager/statistics'

import { getStatisticsOverview } from '@/api/im/manager/statistics'

import GroupSizeChart from './modules/group-size-chart.vue'
import MessageTrendChart from './modules/message-trend-chart.vue'
import MessageTypeChart from './modules/message-type-chart.vue'
import OverviewCards from './modules/overview-cards.vue'
import TopSendersChart from './modules/top-senders-chart.vue'
import UserTrendChart from './modules/user-trend-chart.vue'

defineOptions({ name: 'ImStatistics' })

const overview = ref<ImStatisticsManagerOverviewRespVO>() // 父页只拉概览数据；趋势 / 分布组件各自独立拉取，互不阻塞
const overviewLoading = ref(false)

/** 初始化 */
onMounted(async () => {
  overviewLoading.value = true
  try {
    overview.value = await getStatisticsOverview()
  } finally {
    overviewLoading.value = false
  }
})
</script>

<template>
  <div>
    <!-- 概览卡片 -->
    <OverviewCards :overview="overview" :loading="overviewLoading" />

    <!-- 趋势：消息 + 用户 -->
    <ElRow :gutter="16">
      <ElCol :xl="12" :lg="12" :md="24" :sm="24" :xs="24">
        <MessageTrendChart />
      </ElCol>
      <ElCol :xl="12" :lg="12" :md="24" :sm="24" :xs="24">
        <UserTrendChart />
      </ElCol>
    </ElRow>

    <!-- 分布：内容类型 + 群规模 + TOP 发送者 -->
    <ElRow :gutter="16">
      <ElCol :xl="8" :lg="8" :md="24" :sm="24" :xs="24">
        <MessageTypeChart />
      </ElCol>
      <ElCol :xl="8" :lg="8" :md="24" :sm="24" :xs="24">
        <GroupSizeChart />
      </ElCol>
      <ElCol :xl="8" :lg="8" :md="24" :sm="24" :xs="24">
        <TopSendersChart />
      </ElCol>
    </ElRow>
  </div>
</template>
