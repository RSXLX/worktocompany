<!-- 排班日历 - 按分类视图 -->
<script lang="ts" setup>
import { DICT_TYPE } from '@/utils/constants'
import { getIntDictOptions } from '@/utils/dict'

import CalendarDateCell from './date-cell.vue'
import CalendarLegend from './legend.vue'
import { useCalendar } from './use-calendar'

const {
  loading,
  currentDate,
  calendarDayMap,
  holidaySet,
  loadHolidays,
  fetchCalendar,
  watchMonth
} = useCalendar()

const selectedType = ref<number>() // 当前选中的班组类型（枚举 MES_CAL_CALENDAR_TYPE）

/** 查询当前月份的排班日历，按选中分类过滤 */
function doFetch() {
  if (!selectedType.value) {
    return
  }
  fetchCalendar({ queryType: 'TYPE', calendarType: selectedType.value })
}

/** 点击左侧分类后切换并刷新日历 */
function onSelectType(value: number) {
  selectedType.value = value
  doFetch()
}

/** 监听月份切换，重新加载当月排班 */
watchMonth(() => {
  if (selectedType.value) {
    doFetch()
  }
})

/** 初始化：加载节假日，并默认选中第一个分类 */
onMounted(() => {
  loadHolidays()
  const opts = getIntDictOptions(DICT_TYPE.MES_CAL_CALENDAR_TYPE)
  if (opts.length > 0) {
    onSelectType(opts[0].value as number)
  }
})
</script>

<template>
  <div class="flex lt-md:flex-col">
    <!-- 左侧：班组类型选择 -->
    <div
      class="w-150px shrink-0 mr-12px lt-md:w-full lt-md:mb-12px border border-solid border-[var(--el-border-color)] rounded-4px overflow-hidden"
    >
      <div
        v-for="dict in getIntDictOptions(DICT_TYPE.MES_CAL_CALENDAR_TYPE)"
        :key="dict.value"
        class="px-16px py-10px cursor-pointer text-14px text-[var(--el-text-color-regular)] border-b border-b-solid border-b-[var(--el-border-color-lighter)] last:border-b-0 hover:bg-[var(--el-fill-color-light)] transition-colors"
        :class="
          selectedType === dict.value
            ? 'bg-[var(--app-blue-tint)] text-[var(--app-blue-color)] font-500'
            : ''
        "
        @click="onSelectType(dict.value)"
      >
        {{ dict.label }}
      </div>
    </div>

    <!-- 右侧：日历 -->
    <div class="min-w-0 flex-1 lt-md:overflow-x-auto">
      <CalendarLegend />
      <ElCalendar v-model="currentDate" v-loading="loading" class="lt-md:min-w-640px">
        <template #date-cell="{ data }">
          <CalendarDateCell
            :day="data.day"
            :holiday-set="holidaySet"
            :calendar-day-map="calendarDayMap"
          />
        </template>
      </ElCalendar>
    </div>
  </div>
</template>
