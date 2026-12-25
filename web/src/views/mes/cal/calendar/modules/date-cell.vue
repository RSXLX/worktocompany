<!-- 排班日历 - 日历格子（公共组件） -->
<script lang="ts" setup>
import type { CalCalendarDayVO } from '@/api/mes/cal/calendar'
import { SolarDay } from 'tyme4ts'

import { MesCalShiftTypeEnum } from '@/utils/constants'

const props = defineProps<{
  day: string // 日期，格式 yyyy-MM-dd
  holidaySet: Set<string> // 节假日集合，key: yyyy-MM-dd
  calendarDayMap: Map<string, CalCalendarDayVO> // 排班数据，key: yyyy-MM-dd
}>()

const dayNumber = computed(() => props.day.split('-')[2]) // 取日期中的"日"部分展示
const isHoliday = computed(() => props.holidaySet.has(props.day))
const isWeekend = computed(() => {
  const date = new Date(props.day)
  const weekDay = date.getDay()
  return weekDay === 0 || weekDay === 6 // 0=周日，6=周六
})

const calDay = computed(() => props.calendarDayMap.get(props.day)) // 当天排班数据
const teamShifts = computed(() => calDay.value?.teamShifts || [])
const shiftType = computed(() => calDay.value?.shiftType) // 当天轮班方式（用于区分配色）

const lunarInfo = computed(() => {
  const parts = props.day.split('-')
  const year = parseInt(parts[0])
  const month = parseInt(parts[1])
  const date = parseInt(parts[2])
  try {
    const solarDay = SolarDay.fromYmd(year, month, date)
    const lunarDay = solarDay.getLunarDay()
    const solarFestival = solarDay.getFestival() // 公历节日，如 元旦
    const lunarFestival = lunarDay.getFestival() // 农历节日，如 春节
    const termDay = solarDay.getTermDay()
    const termName = termDay.getDayIndex() === 0 ? termDay.getSolarTerm().getName() : null // 节气，仅节气当天取值
    const lunarMonthName = lunarDay.getLunarMonth().getName()
    const lunarDayName = lunarDay.getName()
    return {
      solarFestival: solarFestival ? solarFestival.getName() : null,
      lunarFestival: lunarFestival ? lunarFestival.getName() : null,
      termName,
      lunarText: lunarMonthName + lunarDayName // 兜底：显示农历月日，如 正月初一
    }
  } catch {
    return { solarFestival: null, lunarFestival: null, termName: null, lunarText: '' }
  }
}) // 解析当天的农历、节气、节日信息

const lunarDisplay = computed(() => {
  const info = lunarInfo.value
  return info.solarFestival || info.lunarFestival || info.termName || info.lunarText
}) // 优先级：公历节日 > 农历节日 > 节气 > 农历月日

const hasFestivalDay = computed(() => {
  const info = lunarInfo.value
  return !!(info.solarFestival || info.lunarFestival || info.termName)
}) // 当天是否有节日或节气（用于高亮显示农历文字）
</script>

<template>
  <div class="h-full p-4px flex flex-col overflow-hidden">
    <!-- 顶部：日期数字 + 上班/休息标签 -->
    <div class="flex justify-between items-center shrink-0">
      <span class="text-14px font-500" :class="{ 'text-[var(--el-color-danger)]': isWeekend }">
        {{ dayNumber }}
      </span>
      <span v-if="isHoliday" class="text-12px text-[var(--el-color-success)]">休</span>
    </div>
    <!-- 农历 / 节气 / 节日显示 -->
    <div
      class="text-11px text-[var(--el-text-color-secondary)] mt-1px shrink-0 truncate"
      :class="{ 'text-[var(--el-color-success)]': hasFestivalDay }"
    >
      {{ lunarDisplay }}
    </div>
    <!-- 班次列表：节假日不显示排班 -->
    <!--
      配色规则（sort 对应轮班方式中的班次顺序）：
        sort=1  白班  → 绿色
        sort=2  中班  → 三班倒用橙色，两班倒用灰色
        sort=3  夜班  → 灰色
    -->
    <div v-if="!isHoliday" class="mt-2px flex flex-col gap-1px overflow-hidden">
      <div v-for="item in teamShifts" :key="item.sort">
        <!-- sort=1 白班：绿色 -->
        <div
          v-if="item.sort === 1"
          class="shift-tag"
          :style="{ '--shift-color': 'var(--app-tone-3)' }"
        >
          {{ item.shiftName }} · {{ item.teamName }}
        </div>
        <!-- sort=2 中班：三班倒时橙色，两班倒时灰色 -->
        <div
          v-else-if="item.sort === 2"
          class="shift-tag"
          :style="
            shiftType === MesCalShiftTypeEnum.THREE ? '--shift-color: var(--app-tone-2)' : undefined
          "
        >
          {{ item.shiftName }} · {{ item.teamName }}
        </div>
        <!-- sort=3 夜班：灰色 -->
        <div v-else-if="item.sort === 3" class="shift-tag">
          {{ item.shiftName }} · {{ item.teamName }}
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* 紧凑的班次标签：替代 el-button，减少纵向占用 */
.shift-tag {
  width: 100%;
  padding: 1px 6px;
  overflow: hidden;
  font-size: 11px;
  line-height: 1.5;
  color: var(--shift-color, var(--el-text-color-secondary));
  text-overflow: ellipsis;
  white-space: nowrap;
  background: color-mix(
    in srgb,
    var(--shift-color, var(--el-text-color-secondary)) 14%,
    transparent
  );
  border-radius: 5px;
}
</style>
