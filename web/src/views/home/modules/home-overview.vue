<!-- 我的概况：几个可以点进去处理的数字 -->
<script lang="ts" setup>
import {
  getHomeAttendancePage,
  getHomeProcessInstancePage,
  getHomeRevisionTaskPage,
  getHomeTaskPage,
  getHomeTodoTaskPage,
  getHomeWorkItemPage
} from '@/api/home'
import {
  BpmProcessInstanceStatus,
  OA_ATTENDANCE_STATUS,
  OA_ATTENDANCE_TYPE,
  OA_TASK_STATUS
} from '@/utils/constants'
import { getMonthRange } from '@/utils/date'
import { checkPermi } from '@/utils/permission'

import { useHomeCard } from './use-home-card'

defineOptions({ name: 'HomeOverview' })

const router = useRouter()

const canTodo = checkPermi(['bpm:task:query'])
const canProcess = checkPermi(['bpm:process-instance:query'])
const canTask = checkPermi(['oa:task:query'])
const canWorkItem = checkPermi(['pms:pm:work-item:query'])

const todoCount = ref<number>()
const revisionCount = ref(0)
const runningCount = ref<number>()
const taskCount = ref<number>()
const workItemCount = ref<number>()
const attendance = ref<{ days: number; late: number; early: number }>()

const page = { pageNo: 1, pageSize: 1 }

const { ready, refresh } = useHomeCard(async () => {
  // 各项互不影响：单项失败时保留原值，显示「—」
  await Promise.allSettled([
    canTodo && getHomeTodoTaskPage(page).then((data) => (todoCount.value = data.total)),
    canTodo && getHomeRevisionTaskPage(page).then((data) => (revisionCount.value = data.total)),
    canProcess &&
      getHomeProcessInstancePage({ ...page, status: BpmProcessInstanceStatus.RUNNING }).then(
        (data) => (runningCount.value = data.total)
      ),
    canTask &&
      Promise.all(
        [OA_TASK_STATUS.NEW, OA_TASK_STATUS.RECEIVED, OA_TASK_STATUS.IN_PROGRESS].map((status) =>
          getHomeTaskPage({ ...page, status, canceled: false })
        )
      ).then((list) => (taskCount.value = list.reduce((sum, data) => sum + data.total, 0))),
    canWorkItem && getHomeWorkItemPage(page).then((data) => (workItemCount.value = data.total)),
    loadAttendance()
  ])
})

/** 本月出勤：上班打卡的天数，以及迟到、早退次数 */
async function loadAttendance() {
  const { list } = await getHomeAttendancePage({
    pageNo: 1,
    pageSize: 200,
    attendanceTime: getMonthRange(new Date())
  })
  attendance.value = {
    days: list.filter((item) => item.type === OA_ATTENDANCE_TYPE.CLOCK_IN).length,
    late: list.filter((item) => item.status === OA_ATTENDANCE_STATUS.LATE).length,
    early: list.filter((item) => item.status === OA_ATTENDANCE_STATUS.EARLY).length
  }
}

const attendanceHint = computed(() => {
  const { late = 0, early = 0 } = attendance.value ?? {}
  if (!late && !early) {
    return '没有迟到早退'
  }
  return [late && `迟到 ${late} 次`, early && `早退 ${early} 次`].filter(Boolean).join('，')
})

const link = (name: string) => (router.hasRoute(name) ? { name } : undefined)

defineExpose({ refresh })
</script>

<template>
  <StatGroup :min-width="180">
    <StatItem
      v-if="canTodo"
      :hint="revisionCount ? `另有 ${revisionCount} 项退回待修改` : '等你处理的审批'"
      :loading="!ready"
      :to="link('BpmTodoTask')"
      :value="todoCount"
      label="待我审批"
    />
    <StatItem
      v-if="canProcess"
      :loading="!ready"
      :to="link('BpmProcessInstanceMy')"
      :value="runningCount"
      hint="我发起、还在审批中"
      label="进行中的申请"
    />
    <StatItem
      v-if="canTask"
      :loading="!ready"
      :to="link('OaTaskMy')"
      :value="taskCount"
      hint="分派给我、还没完成"
      label="任务"
    />
    <StatItem
      v-if="canWorkItem"
      :loading="!ready"
      :to="link('PmsWorkbench')"
      :value="workItemCount"
      hint="我负责的需求、任务与缺陷"
      label="项目事项"
    />
    <StatItem
      :hint="attendanceHint"
      :loading="!ready"
      :to="link('OaAttendanceMy')"
      :value="attendance?.days"
      label="本月出勤"
      suffix="天"
    />
  </StatGroup>
</template>
