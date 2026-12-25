<script lang="ts" setup>
import type { OaAttendanceRespVO } from '@/api/oa/attendance'

import { computed, onMounted, ref } from 'vue'

import { useToast } from '@wot-ui/ui/components/wd-toast'

import { clockAttendance, getMyTodayAttendanceList } from '@/api/oa/attendance'
import { getDictLabel } from '@/hooks/useDict'
import { DICT_TYPE } from '@/utils/constants'
import { formatDate } from '@/utils/date'

const loadError = ref(false) // 加载失败时显示重试入口
const loading = ref(false) // 防止重复加载

const toast = useToast()
const attendance = ref<OaAttendanceRespVO>() // 今日最近打卡
const clockLoading = ref(false) // 打卡提交中

const attendanceText = computed(() => {
  if (!attendance.value?.type) {
    return '未打卡'
  }
  return getDictLabel(DICT_TYPE.OA_ATTENDANCE_TYPE, attendance.value.type)
}) // 今日最近打卡类型
const attendanceDescription = computed(() => {
  if (!attendance.value?.attendanceTime) {
    return '今天还没有考勤记录'
  }
  const status = getDictLabel(DICT_TYPE.OA_ATTENDANCE_STATUS, attendance.value.status)
  return `${formatDate(attendance.value.attendanceTime, 'HH:mm:ss')} · ${status}`
}) // 今日最近打卡说明

/** 页面跳转 */
function handleGo(url: string) {
  uni.navigateTo({ url })
}

/** 今日考勤打卡 */
async function handleClock() {
  if (clockLoading.value) {
    return
  }
  clockLoading.value = true
  try {
    await clockAttendance()
    toast.success('打卡成功')
    attendance.value = (await getMyTodayAttendanceList()).slice(-1)[0]
  } finally {
    clockLoading.value = false
  }
}

/** 加载面板数据，失败不展示为零值或空列表 */
async function loadData() {
  if (loading.value) {
    return
  }
  loading.value = true
  try {
    attendance.value = (await getMyTodayAttendanceList()).slice(-1)[0]
    loadError.value = false
  } catch {
    loadError.value = true
  } finally {
    loading.value = false
  }
}

/** 初始化 */
onMounted(loadData)
</script>

<template>
  <view class="bg-white p-24rpx shadow-sm rounded-12rpx" @click="handleGo('/pages-oa/attendance/my/index')">
    <view v-if="loadError" class="py-24rpx text-center text-26rpx" @click.stop="loadData">
      今日考勤加载失败，点击重试
    </view>
    <view v-else class="flex items-center justify-between gap-24rpx">
      <view class="min-w-0">
        <view class="truncate text-32rpx text-[#333] font-semibold">
          {{ attendanceText }}
        </view>
        <view class="mt-8rpx truncate text-26rpx text-[#999]">
          {{ attendanceDescription }}
        </view>
      </view>
      <view @click.stop>
        <wd-button type="primary" :loading="clockLoading" @click="handleClock">
          打卡
        </wd-button>
      </view>
    </view>
  </view>
</template>
