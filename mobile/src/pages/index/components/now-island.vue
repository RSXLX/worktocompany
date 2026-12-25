<!-- 工作台顶部的浮岛：问候，以及现在要处理的审批；深浅色主题下都是黑色 -->
<script lang="ts" setup>
import type { BpmTaskRespVO } from '@/api/bpm/task'

import { storeToRefs } from 'pinia'
import { computed, ref } from 'vue'

import { useToast } from '@wot-ui/ui/components/wd-toast'
import dayjs from 'dayjs'

import { getTaskTodoPage } from '@/api/bpm/task'
import { clockAttendance, getMyTodayAttendanceList } from '@/api/oa/attendance'
import { getUnreadNotifyMessageCount } from '@/api/system/notify/message'
import { useAccess } from '@/hooks/useAccess'
import { useUserStore } from '@/store'
import { formatDate, formatPast } from '@/utils/date'
import { setTabParams } from '@/utils/url'

defineOptions({ name: 'NowIsland' })

const MAX_ROWS = 2 // 只放最新两条，其余在「审批」页

const { userInfo } = storeToRefs(useUserStore())
const { hasAccessByCodes } = useAccess()

const toast = useToast()

const loaded = ref(false)
const tasks = ref<BpmTaskRespVO[]>([]) // 最新的待办审批
const todoCount = ref(0)
const unreadCount = ref(0)

const clockTime = ref<string>() // 今日最近一次打卡时间
const clockLoading = ref(false) // 打卡提交中

const GREETINGS: [number, string][] = [[6, '夜深了'], [9, '早上好'], [12, '上午好'], [14, '中午好'], [18, '下午好'], [24, '晚上好']]
const greeting = computed(() => {
  const hour = new Date().getHours()
  return GREETINGS.find(([end]) => hour < end)![1]
})
const today = computed(() => dayjs().format('M 月 D 日'))

/** 加载待办审批与未读消息；任一失败不影响另一个 */
async function loadData() {
  const canQueryTask = hasAccessByCodes(['bpm:task:query'])
  const [taskPage, unread] = await Promise.allSettled([
    canQueryTask ? getTaskTodoPage({ pageNo: 1, pageSize: MAX_ROWS }) : Promise.resolve({ list: [], total: 0 }),
    getUnreadNotifyMessageCount(),
  ])
  if (taskPage.status === 'fulfilled') {
    tasks.value = taskPage.value.list
    todoCount.value = taskPage.value.total
  }
  if (unread.status === 'fulfilled') {
    unreadCount.value = unread.value
  }
  loaded.value = true
}

/** 加载今日打卡；没有考勤权限的用户不显示 */
async function loadAttendance() {
  const last = (await getMyTodayAttendanceList()).at(-1)
  clockTime.value = last?.attendanceTime ? `${formatDate(last.attendanceTime, 'HH:mm')} 已打卡` : '今天还没打卡'
}

/** 考勤打卡 */
async function handleClock() {
  if (clockLoading.value) {
    return
  }
  clockLoading.value = true
  try {
    await clockAttendance()
    toast.success('打卡成功')
    await loadAttendance()
  } finally {
    clockLoading.value = false
  }
}

/** 打开审批详情 */
function handleDetail(item: BpmTaskRespVO) {
  uni.navigateTo({ url: `/pages-bpm/process-instance/detail/index?id=${item.processInstance.id}&taskId=${item.id}` })
}

/** 打开待办审批页签 */
function handleTodo() {
  setTabParams({ tab: 'todo' })
  uni.switchTab({ url: '/pages/bpm/index' })
}

/** 打开消息页签 */
function handleMessage() {
  uni.switchTab({ url: '/pages/message/index' })
}

/** 初始化，从详情页返回时也重新加载 */
onShow(() => {
  loadData()
  loadAttendance().catch(() => {}) // 失败时不显示打卡入口
})
</script>

<template>
  <view class="now-island app-theme-dark">
    <view class="now-island__head">
      <view class="min-w-0 flex-1">
        <view class="now-island__hello">
          {{ greeting }}，{{ userInfo.nickname || userInfo.username }}
        </view>
      </view>
      <text class="now-island__date">{{ today }}</text>
    </view>

    <view v-for="item in tasks" :key="item.id" class="now-island__row" @click="handleDetail(item)">
      <yd-avatar :name="item.processInstance?.startUser?.nickname" :src="item.processInstance?.startUser?.avatar" :size="76" />
      <view class="min-w-0 flex-1">
        <view class="now-island__title">
          {{ item.processInstance?.name }}
        </view>
        <view class="now-island__note">
          {{ item.processInstance?.startUser?.nickname }} · {{ item.name }}
        </view>
      </view>
      <view class="now-island__state">
        <text class="now-island__status">待审批</text>
        <text class="now-island__time">{{ formatPast(item.createTime) }}</text>
      </view>
    </view>
    <view v-if="loaded && !tasks.length" class="now-island__empty">
      没有要处理的审批
    </view>

    <view class="now-island__foot">
      <view class="now-island__count" @click="handleTodo">
        <view class="now-island__dot bg-[var(--app-tone-2)]" />
        待审批 {{ todoCount }}
      </view>
      <view class="now-island__count" @click="handleMessage">
        <view class="now-island__dot bg-[var(--app-tone-1)]" />
        未读 {{ unreadCount }}
      </view>
      <template v-if="clockTime">
        <text class="now-island__clock">{{ clockTime }}</text>
        <view class="now-island__button" :class="{ 'is-loading': clockLoading }" @click="handleClock">
          打卡
        </view>
      </template>
    </view>
  </view>
</template>

<style lang="scss" scoped>
.now-island {
  margin: 8px 12px 12px;
  overflow: hidden;
  color: var(--app-text-color-primary);
  background-color: #08080a;
  border: 1px solid rgba(255, 255, 255, 0.16);
  border-radius: 23px;

  &__head {
    display: flex;
    gap: 12px;
    align-items: center;
    padding: 14px 16px 8px;
  }

  &__hello {
    overflow: hidden;
    font-size: 17px;
    font-weight: 600;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &__date,
  &__time,
  &__note {
    font-size: 12px;
    color: var(--app-text-color-secondary);
  }

  &__row {
    display: flex;
    gap: 12px;
    align-items: center;
    height: 60px;
    padding: 0 16px;

    &:active {
      background-color: rgba(255, 255, 255, 0.07);
    }
  }

  &__title,
  &__note {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &__title {
    font-size: 15px;
    font-weight: 600;
  }

  &__note {
    margin-top: 3px;
  }

  &__state {
    display: flex;
    flex: none;
    flex-direction: column;
    gap: 5px;
    align-items: flex-end;
  }

  &__status {
    padding: 0 8px;
    font-size: 12px;
    line-height: 20px;
    color: var(--app-tone-2);
    background-color: var(--app-tone-2-tint);
    border-radius: 10px;
  }

  &__empty {
    padding: 10px 16px 14px;
    font-size: 14px;
    color: var(--app-text-color-secondary);
  }

  &__foot {
    display: flex;
    gap: 14px;
    align-items: center;
    padding: 0 8px 0 16px;
    margin-top: 6px;
    border-top: 1px solid rgba(255, 255, 255, 0.09);
  }

  &__count {
    display: flex;
    gap: 7px;
    align-items: center;
    height: 46px;
    font-size: 13px;
    color: var(--app-text-color-regular);
  }

  &__clock {
    flex: 1;
    overflow: hidden;
    font-size: 12px;
    color: var(--app-text-color-secondary);
    text-align: right;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &__button {
    flex: none;
    height: 30px;
    padding: 0 14px;
    font-size: 13px;
    font-weight: 600;
    line-height: 30px;
    color: #0b0b0d;
    background-color: #ffffff;
    border-radius: 15px;

    &.is-loading {
      opacity: 0.5;
    }
  }

  &__dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
  }
}
</style>
