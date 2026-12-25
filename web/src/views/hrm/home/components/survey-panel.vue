<!-- 一组人事指标：标题、时间范围与可点击的数字 -->
<script lang="ts" setup>
import type { RouteLocationRaw } from 'vue-router'

defineOptions({ name: 'HrmSurveyPanel' })

defineProps<{
  title: string
  note?: string
  items: {
    label: string
    value?: number | string
    suffix?: string
    to?: RouteLocationRaw // 没有权限或没有数据时不传，只展示数字
  }[]
  minWidth?: number
}>()
</script>

<template>
  <section class="mb-20px">
    <div class="mb-10px flex items-baseline gap-10px">
      <h2 class="m-0 text-15px font-600">{{ title }}</h2>
      <span v-if="note" class="text-12px text-[var(--el-text-color-secondary)]">{{ note }}</span>
    </div>
    <StatGroup :min-width="minWidth ?? 130">
      <StatItem v-for="item in items" :key="item.label" v-bind="item" />
    </StatGroup>
  </section>
</template>
