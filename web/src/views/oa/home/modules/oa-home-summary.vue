<!-- 今日考勤与四项数量；各项独立加载，某一项失败不影响其它 -->
<script setup lang="ts">
import type { OaAttendanceRespVO } from '@/api/oa/attendance'

import { getReceivedAnnouncementPage } from '@/api/oa/announcement'
import { clockAttendance, getMyTodayAttendanceList } from '@/api/oa/attendance'
import { getMyContactPage } from '@/api/oa/contact'
import { getDiscussionPage } from '@/api/oa/discussion'
import { getTaskStatusCount } from '@/api/oa/task'
import { DICT_TYPE, OA_TASK_STATUS } from '@/utils/constants'
import { formatDate } from '@/utils/date'
import { getDictLabel } from '@/utils/dict'
import { checkPermi } from '@/utils/permission'

defineOptions({ name: 'OaHomeSummary' })

const { push } = useRouter()
const message = useMessage()

const onePage = { pageNo: 1, pageSize: 1 }
const stats = reactive(
  [
    {
      label: '新任务',
      hint: '还没有开始处理',
      to: '/oa/task/my',
      load: async () => (await getTaskStatusCount())[OA_TASK_STATUS.NEW] || 0
    },
    {
      label: '未读公告',
      hint: '收到的公告通知',
      to: '/oa/announcement/my',
      permission: 'oa:announcement:query',
      load: async () => (await getReceivedAnnouncementPage({ ...onePage, readStatus: false })).total
    },
    {
      label: '讨论',
      hint: '全部讨论与投票',
      to: '/oa/discussion/list',
      permission: 'oa:discussion:query',
      load: async () => (await getDiscussionPage(onePage)).total
    },
    {
      label: '我的联系人',
      hint: '本人持有的联系人',
      to: { name: 'OaContact' },
      permission: 'oa:contact:query',
      load: async () => (await getMyContactPage(onePage)).total
    }
  ]
    .filter((item) => !item.permission || checkPermi([item.permission]))
    .map((item) => ({ ...item, value: undefined as number | undefined, loading: true }))
)

const clockLoading = ref(false)
const attendanceLoading = ref(true)
const attendanceFailed = ref(false)
const attendances = ref<OaAttendanceRespVO[]>([])

const attendanceNote = computed(() => {
  if (attendanceLoading.value) {
    return '正在读取今天的记录'
  }
  if (attendanceFailed.value) {
    return '考勤记录加载失败'
  }
  return attendances.value.length
    ? attendances.value
        .map((item) => {
          const type = getDictLabel(DICT_TYPE.OA_ATTENDANCE_TYPE, item.type)
          const status = getDictLabel(DICT_TYPE.OA_ATTENDANCE_STATUS, item.status)
          return `${type} ${formatDate(item.attendanceTime, 'HH:mm')}（${status}）`
        })
        .join('，')
    : '今天还没有打卡'
})

/** 读取今天的打卡记录 */
async function getAttendances() {
  attendanceFailed.value = false
  try {
    attendances.value = await getMyTodayAttendanceList()
  } catch {
    attendanceFailed.value = true
  } finally {
    attendanceLoading.value = false
  }
}

/** 打卡后只刷新考勤 */
async function handleClock() {
  clockLoading.value = true
  try {
    await clockAttendance()
    message.success('打卡成功')
    await getAttendances()
  } finally {
    clockLoading.value = false
  }
}

/** 初始化 */
onMounted(() => {
  getAttendances()
  stats.forEach(async (item) => {
    try {
      item.value = await item.load()
    } catch {
      item.hint = '加载失败，刷新页面重试'
    } finally {
      item.loading = false
    }
  })
})
</script>

<template>
  <ContentWrap>
    <div class="flex flex-wrap items-center gap-14px">
      <IconTile :size="42" icon="lucide:map-pin-check" tone="teal" />
      <div class="min-w-0 flex-1">
        <div class="text-15px font-600">今日考勤</div>
        <div class="mt-2px text-13px text-[var(--el-text-color-secondary)]">
          {{ attendanceNote }}
        </div>
      </div>
      <ElButton link type="primary" @click="push('/oa/attendance/my')">考勤记录</ElButton>
      <ElButton :loading="clockLoading" type="primary" @click="handleClock">打卡</ElButton>
    </div>
  </ContentWrap>
  <StatGroup class="mb-16px">
    <StatItem
      v-for="item in stats"
      :key="item.label"
      :hint="item.hint"
      :label="item.label"
      :loading="item.loading"
      :to="item.to"
      :value="item.value"
    />
  </StatGroup>
</template>
