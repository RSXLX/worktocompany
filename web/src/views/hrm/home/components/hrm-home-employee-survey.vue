<script lang="ts" setup>
import type { HrmHrHomeEmployeeSurveyVO } from '@/api/hrm/home'
import type { HrmEmployeeSurveyTypeValue } from '@/utils/constants'
import dayjs from 'dayjs'

import { formatDateRangeText } from '@/utils/date'
import { checkPermi } from '@/utils/permission'
import { HrmEmployeeStatusTab, HrmEmployeeSurveyType } from '@/utils/constants'

import SurveyPanel from './survey-panel.vue'

defineOptions({ name: 'HrmHomeEmployeeSurvey' })

const props = defineProps<{
  survey?: HrmHrHomeEmployeeSurveyVO
}>()

const canQueryEmployee = checkPermi(['hrm:employee:query']) // 是否拥有员工查询权限
const currentMonthRange = formatDateRangeText(
  dayjs().startOf('month'),
  dayjs().endOf('month'),
  'YYYY.MM.DD'
)

/** 人事概况对应的员工列表 */
function getRoute(surveyType?: HrmEmployeeSurveyTypeValue) {
  if (!canQueryEmployee) {
    return undefined
  }
  const query =
    surveyType === undefined ? { statusCategory: HrmEmployeeStatusTab.ACTIVE } : { surveyType }
  return { name: 'HrmEmployee', query }
}

const surveyItems = computed(() => [
  {
    label: '在职',
    value: props.survey?.activeCount || 0,
    to: getRoute()
  },
  {
    label: '入职',
    value: props.survey?.entryThisMonthCount || 0,
    to: getRoute(HrmEmployeeSurveyType.ENTRY)
  },
  {
    label: '待入职',
    value: props.survey?.pendingEntryThisMonthCount || 0,
    to: getRoute(HrmEmployeeSurveyType.PENDING_ENTRY)
  },
  {
    label: '离职',
    value: props.survey?.leaveThisMonthCount || 0,
    to: getRoute(HrmEmployeeSurveyType.LEAVE)
  },
  {
    label: '待离职',
    value: props.survey?.pendingLeaveThisMonthCount || 0,
    to: getRoute(HrmEmployeeSurveyType.PENDING_LEAVE)
  },
  {
    label: '转正',
    value: props.survey?.regularThisMonthCount || 0,
    to: getRoute(HrmEmployeeSurveyType.REGULAR)
  },
  {
    label: '调岗',
    value: props.survey?.transferThisMonthCount || 0,
    to: getRoute(HrmEmployeeSurveyType.TRANSFER)
  }
])
</script>

<template>
  <SurveyPanel :items="surveyItems" :min-width="100" :note="currentMonthRange" title="人事概况" />
</template>
