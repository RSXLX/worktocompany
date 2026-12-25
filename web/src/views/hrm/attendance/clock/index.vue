<!-- 考勤打卡管理 -->
<script lang="ts" setup>
import AttendanceClockOverview from './modules/attendance-clock-overview.vue'
import AttendanceClockRecordList from './modules/attendance-clock-record-list.vue'

defineOptions({ name: 'HrmAttendanceClock' })

const activeTab = ref('overview') // 当前页签
</script>

<template>
  <ElTabs v-model="activeTab">
    <ElTabPane label="打卡概况" name="overview" lazy>
      <AttendanceClockOverview />
    </ElTabPane>
    <ElTabPane label="打卡明细" name="record" lazy>
      <AttendanceClockRecordList />
    </ElTabPane>
  </ElTabs>
</template>
