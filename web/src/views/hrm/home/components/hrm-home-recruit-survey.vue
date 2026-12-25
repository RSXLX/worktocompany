<script lang="ts" setup>
import type { HrmHrHomeRecruitSurveyVO } from '@/api/hrm/home'
import dayjs from 'dayjs'

import { formatDateRangeText } from '@/utils/date'
import { checkPermi } from '@/utils/permission'
import { HrmRecruitCandidateStatus } from '@/utils/constants'

import SurveyPanel from './survey-panel.vue'

defineOptions({ name: 'HrmHomeRecruitSurvey' })

const props = defineProps<{
  survey?: HrmHrHomeRecruitSurveyVO
}>()

const canQueryRecruitPost = checkPermi(['hrm:recruit:post:query']) // 是否拥有招聘职位查询权限
const canQueryRecruitCandidate = checkPermi(['hrm:recruit:candidate:query']) // 是否拥有候选人查询权限
const recruitRange = formatDateRangeText(dayjs().subtract(6, 'month'), dayjs(), 'YYYY.MM.DD')

/** 某个状态的候选人列表 */
const getCandidateRoute = (status: number) =>
  canQueryRecruitCandidate ? { name: 'HrmRecruitCandidate', query: { status } } : undefined

const surveyItems = computed(() => [
  {
    label: '正在招聘职位',
    value: props.survey?.recruitingPostCount || 0,
    to: canQueryRecruitPost ? { name: 'HrmRecruitPost' } : undefined
  },
  {
    label: '评选中',
    value: props.survey?.candidateInProcessCount || 0
  },
  {
    label: '待入职',
    value: props.survey?.pendingEntryCount || 0,
    to: getCandidateRoute(HrmRecruitCandidateStatus.PENDING_ENTRY)
  },
  {
    label: '已入职',
    value: props.survey?.joinedCount || 0,
    to: getCandidateRoute(HrmRecruitCandidateStatus.JOINED)
  }
])
</script>

<template>
  <SurveyPanel :items="surveyItems" :note="recruitRange" title="招聘动态" />
</template>
