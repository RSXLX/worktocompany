<!-- 团队工作台 -->
<script lang="ts" setup>
import type { HrmHomeCalendarItemRespVO, HrmTeamHomeStatisticsRespVO } from '@/api/hrm/home'
import { getTeamHomeCalendar, getTeamHomeStatisticsSummary } from '@/api/hrm/home'
import { HrmHomeCalendarItemType } from '@/utils/constants'

import { HrmHomeCalendar } from '../components'
import HrmTeamOverview from './modules/hrm-team-overview.vue'
import HrmTeamSurvey from './modules/hrm-team-survey.vue'

defineOptions({ name: 'HrmTeamHome' })

const router = useRouter()
const loading = ref(false)
const summary = ref<HrmTeamHomeStatisticsRespVO>()
const calendarRef = ref<InstanceType<typeof HrmHomeCalendar>>()

/** 获得团队工作台统计 */
async function getSummary() {
  loading.value = true
  try {
    summary.value = await getTeamHomeStatisticsSummary()
  } finally {
    loading.value = false
  }
}

/** 团队日历中的员工事项支持跳转详情 */
function isCalendarItemClickable(item: HrmHomeCalendarItemRespVO) {
  return item.type !== HrmHomeCalendarItemType.NOTE && !!item.typeId
}

/** 打开下属员工档案 */
function openCalendarItem(item: HrmHomeCalendarItemRespVO) {
  if (item.typeId) {
    router.push({ name: 'HrmEmployeeDetail', params: { id: item.typeId } })
  }
}

/** 初始化 */
onMounted(() => {
  getSummary()
  calendarRef.value?.refresh()
})
</script>

<template>
  <div v-loading="loading">
    <ElRow :gutter="16" align="top">
      <ElCol :lg="16" :span="24">
        <HrmTeamOverview
          :leader-employee-id="summary?.leaderEmployeeId"
          :overview="summary?.teamOverview"
        />
        <HrmTeamSurvey :survey="summary?.teamSurvey" />
      </ElCol>

      <ElCol :lg="8" :span="24">
        <HrmHomeCalendar
          ref="calendarRef"
          :get-calendar-items="getTeamHomeCalendar"
          :is-item-clickable="isCalendarItemClickable"
          @item-click="openCalendarItem"
        />
      </ElCol>
    </ElRow>
  </div>
</template>
