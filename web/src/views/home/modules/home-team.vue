<!-- 团队今日考勤：部门负责人可见，数据为所负责部门的成员 -->
<script lang="ts" setup>
import type { SegmentBarItem } from '@/components/segment-bar'
import type { OaAttendanceWeekReportRespVO } from '@/api/oa/attendance'

import dayjs from 'dayjs'

import { getHomeTeamAttendance } from '@/api/home'
import { OA_ATTENDANCE_STATUS } from '@/utils/constants'
import { checkPermi } from '@/utils/permission'

import HomeCard from './home-card.vue'
import { useHomeCard } from './use-home-card'

defineOptions({ name: 'HomeTeam' })

const NAME_COUNT = 6

const canTeam = checkPermi(['oa:attendance:query'])

const members = ref<OaAttendanceWeekReportRespVO[]>([])

const { ready, failed, refresh } = useHomeCard(async () => {
  members.value = await getHomeTeamAttendance(dayjs().format('YYYY-MM-DD'))
})

/** 今天的打卡状态分组 */
const groups = computed(() => {
  const today = dayjs().format('YYYY-MM-DD')
  const result = { normal: [], late: [], away: [], missing: [] } as Record<
    'normal' | 'late' | 'away' | 'missing',
    string[]
  >
  members.value.forEach((member) => {
    const name = member.userName ?? ''
    const status = member.dailyAttendances.find((item) => item.date === today)?.clockInStatus
    if (status === OA_ATTENDANCE_STATUS.LATE) result.late.push(name)
    else if (status === OA_ATTENDANCE_STATUS.LEAVE || status === OA_ATTENDANCE_STATUS.TRAVEL)
      result.away.push(name)
    else if (status) result.normal.push(name)
    else result.missing.push(name)
  })
  return result
})

const segments = computed<SegmentBarItem[]>(() => [
  { name: '正常', value: groups.value.normal.length, color: 'var(--el-color-success)' },
  { name: '迟到', value: groups.value.late.length, color: 'var(--el-color-warning)' },
  { name: '请假出差', value: groups.value.away.length, color: 'var(--app-chart-1)' },
  { name: '未打卡', value: groups.value.missing.length, color: 'var(--el-border-color-dark)' }
])

const missingText = computed(() => {
  const names = groups.value.missing
  return names.length > NAME_COUNT
    ? `${names.slice(0, NAME_COUNT).join('、')} 等 ${names.length} 人`
    : names.join('、')
})
</script>

<template>
  <HomeCard
    v-if="canTeam && (!ready || members.length)"
    :count="members.length"
    :failed="failed"
    :ready="ready"
    :rows="2"
    route-name="OaAttendanceReport"
    title="团队今日考勤"
    @retry="refresh"
  >
    <div class="px-12px pb-8px pt-4px">
      <SegmentBar :items="segments" unit=" 人" />
      <p v-if="missingText" class="mt-12px text-13px text-[var(--el-text-color-secondary)]">
        未打卡：{{ missingText }}
      </p>
    </div>
  </HomeCard>
</template>
