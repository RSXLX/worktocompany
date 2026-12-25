<script lang="ts" setup>
import type { ImStatisticsManagerOverviewRespVO } from '@/api/im/manager/statistics'

import { formatRatioAsPercent } from '@/utils'

defineOptions({ name: 'ImStatisticsOverviewCards' })

const props = withDefaults(
  defineProps<{
    overview?: ImStatisticsManagerOverviewRespVO
    loading?: boolean
  }>(),
  { loading: false }
)

const o = computed<Partial<ImStatisticsManagerOverviewRespVO>>(() => props.overview ?? {}) // 概览数据兜底，避免 loading 阶段 overview 未就绪时取值报错

/** 环比昨日（%），昨日没有数据时为空 */
function calcRatio(today: number, yesterday: number) {
  return yesterday ? Number(formatRatioAsPercent(today - yesterday, yesterday, 1)) : undefined
}

const stats = computed(() => {
  const v = o.value
  const messageToday = (v.privateMessageToday ?? 0) + (v.groupMessageToday ?? 0)
  const messageYesterday = (v.privateMessageYesterday ?? 0) + (v.groupMessageYesterday ?? 0)
  return [
    { label: '总用户', value: v.totalUser ?? 0, hint: `今日新增 ${v.newUserToday ?? 0}` },
    { label: '总群组', value: v.totalGroup ?? 0, hint: `今日新增 ${v.newGroupToday ?? 0}` },
    {
      label: '日活用户',
      value: v.activeUserDaily ?? 0,
      hint: `周活 ${v.activeUserWeekly ?? 0}，月活 ${v.activeUserMonthly ?? 0}`
    },
    {
      label: '今日消息',
      value: messageToday,
      delta: calcRatio(messageToday, messageYesterday),
      hint: `私聊 ${v.privateMessageToday ?? 0}，群聊 ${v.groupMessageToday ?? 0}`
    }
  ]
})
</script>

<template>
  <StatGroup class="mb-16px">
    <StatItem v-for="item in stats" :key="item.label" :loading="loading" v-bind="item" />
  </StatGroup>
</template>
