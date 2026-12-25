<!-- 今日指标：数值、昨日与环比；放在 StatGroup 里 -->
<script lang="ts" setup>
import { calculateRelativeRate } from '@/utils'

defineOptions({ name: 'ComparisonCard' })

const props = withDefaults(
  defineProps<{
    title?: string
    prefix?: string
    value?: number | string
    reference?: number | string
    decimals?: number
  }>(),
  { title: '', prefix: '', value: 0, reference: 0, decimals: 0 }
)

const percent = computed(() =>
  Number(calculateRelativeRate(Number(props.value), Number(props.reference)))
)
const format = (value: number | string) =>
  Number(value).toLocaleString('zh-CN', {
    minimumFractionDigits: props.decimals,
    maximumFractionDigits: props.decimals
  })
</script>

<template>
  <StatItem
    :decimals="decimals"
    :delta="percent"
    :hint="`昨日 ${prefix}${format(reference)}`"
    :label="title"
    :prefix="prefix"
    :value="Number(value)"
  />
</template>
