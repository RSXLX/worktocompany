<!-- 问候、日期与打卡 -->
<script lang="ts" setup>
import type { OaAttendanceRespVO } from '@/api/oa/attendance'

import dayjs from 'dayjs'

import { getHomeProfile, getHomeTodayAttendanceList } from '@/api/home'
import { clockAttendance } from '@/api/oa/attendance'
import { useUserStore } from '@/store/modules/user'
import { OA_ATTENDANCE_STATUS, OA_ATTENDANCE_TYPE } from '@/utils/constants'

import { useHomeCard } from './use-home-card'

defineOptions({ name: 'HomeHeader' })

const emit = defineEmits<{ clocked: [] }>()

const message = useMessage()
const userStore = useUserStore()

const deptName = ref('')
const now = ref(dayjs())

const greeting = computed(() => {
  const hour = now.value.hour()
  if (hour < 5) return '夜深了'
  if (hour < 11) return '早上好'
  if (hour < 13) return '中午好'
  if (hour < 18) return '下午好'
  return '晚上好'
})
const dateText = computed(() =>
  now.value.toDate().toLocaleDateString('zh-CN', { month: 'long', day: 'numeric', weekday: 'long' })
)

const records = ref<OaAttendanceRespVO[]>([])
const { ready, failed, refresh } = useHomeCard(async () => {
  now.value = dayjs()
  records.value = await getHomeTodayAttendanceList()
})
const clockIn = computed(() =>
  records.value.find((item) => item.type === OA_ATTENDANCE_TYPE.CLOCK_IN)
)
const clockOut = computed(() =>
  records.value.find((item) => item.type === OA_ATTENDANCE_TYPE.CLOCK_OUT)
)
const absence = computed(() => {
  if (records.value.some((item) => item.type === OA_ATTENDANCE_TYPE.LEAVE)) return '今天请假'
  if (records.value.some((item) => item.type === OA_ATTENDANCE_TYPE.TRAVEL)) return '今天出差'
  return ''
})

const clocking = ref(false)
/** 打卡：第一次为上班，之后为下班；请求期间禁用按钮，避免连点把下班时间也记上 */
async function handleClock() {
  clocking.value = true
  try {
    await clockAttendance()
    await refresh()
    message.success(clockOut.value ? '下班打卡成功' : '上班打卡成功')
    emit('clocked')
  } finally {
    clocking.value = false
  }
}

const formatTime = (time?: Date) => dayjs(time).format('HH:mm')

onMounted(async () => {
  const profile = await getHomeProfile().catch(() => undefined)
  deptName.value = profile?.dept?.name ?? ''
})
</script>

<template>
  <header class="home-header">
    <div>
      <h1>{{ greeting }}，{{ userStore.getUser.nickname }}</h1>
      <p>
        {{ dateText }}<template v-if="deptName"> · {{ deptName }}</template>
      </p>
    </div>
    <div v-if="ready && !failed" class="home-header__clock">
      <dl>
        <div>
          <dt>上班</dt>
          <dd>
            {{ clockIn ? formatTime(clockIn.attendanceTime) : absence || '未打卡' }}
            <em v-if="clockIn?.status === OA_ATTENDANCE_STATUS.LATE">迟到</em>
          </dd>
        </div>
        <div v-if="clockIn">
          <dt>下班</dt>
          <dd>
            {{ clockOut ? formatTime(clockOut.attendanceTime) : '未打卡' }}
            <em v-if="clockOut?.status === OA_ATTENDANCE_STATUS.EARLY">早退</em>
          </dd>
        </div>
      </dl>
      <ElButton :loading="clocking" :type="clockIn ? undefined : 'primary'" @click="handleClock">
        {{ !clockIn ? '上班打卡' : clockOut ? '更新下班' : '下班打卡' }}
      </ElButton>
    </div>
  </header>
</template>

<style lang="scss" scoped>
.home-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 16px;

  h1 {
    margin: 0;
    font-size: 24px;
    font-weight: 600;
    line-height: 32px;
    letter-spacing: -0.01em;
    color: var(--el-text-color-primary);
  }

  p {
    margin: 2px 0 0;
    font-size: 14px;
    line-height: 22px;
    color: var(--el-text-color-secondary);
  }

  &__clock {
    display: flex;
    padding: 8px 8px 8px 18px;
    background: var(--app-surface-color);
    border: 1px solid var(--el-border-color-light);
    border-radius: var(--app-radius-lg);
    align-items: center;
    gap: 18px;

    dl {
      display: flex;
      margin: 0;
      gap: 20px;
    }

    dt {
      font-size: 12px;
      line-height: 16px;
      color: var(--el-text-color-secondary);
    }

    dd {
      display: flex;
      margin: 0;
      font-size: 14px;
      font-variant-numeric: tabular-nums;
      font-weight: 500;
      line-height: 20px;
      color: var(--el-text-color-primary);
      align-items: center;
      gap: 6px;
    }

    em {
      font-size: 12px;
      font-style: normal;
      font-weight: 400;
      color: var(--el-color-warning);
    }
  }
}

@container (width < 480px) {
  .home-header__clock {
    width: 100%;
    justify-content: space-between;
  }
}
</style>
