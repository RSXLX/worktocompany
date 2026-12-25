<!-- 会员概览卡片 -->
<script lang="ts" setup>
import type { MemberAnalyseRespVO } from '@/api/mall/statistics/member'

import { getMemberAnalyse } from '@/api/mall/statistics/member'
import { CardTitle } from '@/components/card'
import { ShortcutDateRangePicker } from '@/components/shortcut-date-range-picker'
import { calculateRelativeRate, formatFenToYuan } from '@/utils'

defineOptions({ name: 'MemberFunnelCard' })

const loading = ref(true)
const analyseData = ref<MemberAnalyseRespVO>()

/** 时间范围变化时，加载会员概览数据 */
async function handleTimeRangeChange(times: [string, string]) {
  loading.value = true
  try {
    analyseData.value = await getMemberAnalyse({ times })
  } finally {
    loading.value = false
  }
}

const summary = computed(() => {
  const { value, reference } = analyseData.value?.comparison ?? {}
  const delta = (key: 'registerUserCount' | 'visitUserCount' | 'rechargeUserCount') =>
    Number(calculateRelativeRate(value?.[key], reference?.[key]))
  return [
    { label: '注册用户', value: value?.registerUserCount ?? 0, delta: delta('registerUserCount') },
    { label: '活跃用户', value: value?.visitUserCount ?? 0, delta: delta('visitUserCount') },
    { label: '充值用户', value: value?.rechargeUserCount ?? 0, delta: delta('rechargeUserCount') },
    { label: '客单价', value: formatFenToYuan(analyseData.value?.atv || 0), prefix: '¥' }
  ]
})

/** 访客 → 下单 → 成交；条的长度相对访客数 */
const stages = computed(() => {
  const data = analyseData.value
  const list = [
    { label: '访客', value: data?.visitUserCount ?? 0 },
    { label: '下单', value: data?.orderUserCount ?? 0 },
    { label: '成交', value: data?.payUserCount ?? 0 }
  ]
  const max = Math.max(...list.map((item) => item.value), 1)
  return list.map((item) => ({ ...item, width: `${(item.value / max) * 100}%` }))
})
</script>

<template>
  <ElCard v-loading="loading" shadow="never">
    <template #header>
      <div class="flex flex-wrap items-center justify-between gap-8px">
        <CardTitle title="会员概览" />
        <ShortcutDateRangePicker @change="handleTimeRangeChange" />
      </div>
    </template>
    <StatGroup :min-width="130" class="mb-20px">
      <StatItem v-for="item in summary" :key="item.label" v-bind="item" />
    </StatGroup>
    <div v-for="item in stages" :key="item.label" class="member-funnel">
      <span>{{ item.label }}</span>
      <div><i :style="{ width: item.width }"></i></div>
      <strong>{{ item.value }}</strong>
    </div>
  </ElCard>
</template>

<style lang="scss" scoped>
.member-funnel {
  display: grid;
  padding: 9px 4px;
  font-size: 13px;
  color: var(--el-text-color-regular);
  grid-template-columns: 44px 1fr 64px;
  align-items: center;
  gap: 12px;

  div {
    height: 14px;
    background: var(--el-fill-color-light);
    border-radius: 4px;
  }

  i {
    display: block;
    height: 100%;
    background: var(--app-chart-1);
    border-radius: 4px;
    transition: width 0.3s;
  }

  strong {
    font-weight: 600;
    font-variant-numeric: tabular-nums;
    color: var(--el-text-color-primary);
    text-align: right;
  }
}
</style>
