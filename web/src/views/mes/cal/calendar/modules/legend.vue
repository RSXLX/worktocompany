<!-- 排班日历 - 配色图例说明 -->
<template>
  <div
    class="flex items-center flex-wrap gap-x-16px gap-y-4px text-12px text-[var(--el-text-color-regular)] px-2px py-6px"
  >
    <span class="text-[var(--el-text-color-secondary)] shrink-0">配色说明：</span>
    <span class="flex items-center gap-4px">
      <span class="legend-dot bg-[var(--app-chart-3)]"></span>
      白班
    </span>
    <span class="flex items-center gap-4px">
      <span class="legend-dot bg-[var(--app-chart-2)]"></span>
      中班（三班倒）
    </span>
    <span class="flex items-center gap-4px">
      <span class="legend-dot bg-[var(--el-text-color-placeholder)]"></span>
      中班（两班倒）/ 夜班
    </span>
    <span class="flex items-center gap-4px">
      <span class="legend-dot bg-[var(--app-danger-solid)] opacity-60"></span>
      <span class="text-[var(--el-color-danger)]">红色日期</span>
      = 周末
    </span>
    <span class="flex items-center gap-4px">
      <span class="text-[var(--el-color-success)]">休</span>
      = 节假日（不显示排班）
    </span>
  </div>
</template>

<style scoped>
.legend-dot {
  display: inline-block;
  width: 10px;
  height: 10px;
  border-radius: 2px;
  flex-shrink: 0;
}
</style>
