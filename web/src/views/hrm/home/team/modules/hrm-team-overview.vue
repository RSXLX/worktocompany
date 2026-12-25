<script lang="ts" setup>
import type { HrmTeamHomeOverviewVO } from '@/api/hrm/home'
import type { HrmEmployeeSurveyTypeValue } from '@/utils/constants'
import dayjs from 'dayjs'

import { formatDateRangeText } from '@/utils/date'
import { checkPermi } from '@/utils/permission'
import { HrmEmployeeStatusTab, HrmEmployeeSurveyType } from '@/utils/constants'

import SurveyPanel from '../../components/survey-panel.vue'

defineOptions({ name: 'HrmTeamHomeOverview' })

const props = defineProps<{
  leaderEmployeeId?: number
  overview?: HrmTeamHomeOverviewVO
}>()

const canOpenEmployeeList = computed(
  () => !!props.leaderEmployeeId && checkPermi(['hrm:employee:query'])
)
const currentMonthRange = formatDateRangeText(
  dayjs().startOf('month'),
  dayjs().endOf('month'),
  'YYYY.MM.DD'
)

/** 直属团队对应的员工列表 */
function getRoute(surveyType?: HrmEmployeeSurveyTypeValue) {
  if (!canOpenEmployeeList.value) {
    return undefined
  }
  return {
    name: 'HrmEmployee',
    query: {
      leaderEmployeeId: props.leaderEmployeeId,
      statusCategory: surveyType === undefined ? HrmEmployeeStatusTab.ACTIVE : undefined,
      surveyType
    }
  }
}

const overviewItems = computed(() => [
  {
    label: '团队人数',
    value: props.overview?.employeeCount || 0,
    to: getRoute()
  },
  {
    label: '本月入职',
    value: props.overview?.entryThisMonthCount || 0,
    to: getRoute(HrmEmployeeSurveyType.ENTRY)
  },
  {
    label: '本月离职',
    value: props.overview?.leaveThisMonthCount || 0,
    to: getRoute(HrmEmployeeSurveyType.LEAVE)
  },
  {
    label: '本月转正',
    value: props.overview?.regularThisMonthCount || 0,
    to: getRoute(HrmEmployeeSurveyType.REGULAR)
  }
])
</script>

<template>
  <SurveyPanel :items="overviewItems" :note="currentMonthRange" title="我的团队" />
</template>
