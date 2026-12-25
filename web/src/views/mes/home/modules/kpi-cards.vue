<!-- 生产概况：工单、今日产量、合格率、设备，点击进入对应页面 -->
<script lang="ts" setup>
import type { MesHomeSummaryRespVO } from '@/api/mes/home'

defineOptions({ name: 'HomeKpiCards' })

const props = defineProps<{ summary: MesHomeSummaryRespVO }>()

const { hasRoute } = useRouter()

const link = (name: string) => (hasRoute(name) ? { name } : undefined)

/** 合格率 = 合格品 / (合格品 + 不良品)，今天没有检验数据时为空 */
const qualityRate = computed(() => {
  const { todayQualifiedQuantity: good, todayUnqualifiedQuantity: bad } = props.summary
  return good + bad > 0 ? (good / (good + bad)) * 100 : undefined
})
</script>

<template>
  <StatGroup :min-width="220" class="mb-16px">
    <StatItem
      :hint="`待排产 ${summary.workOrderPrepareCount}，已完成 ${summary.workOrderFinishedCount}`"
      :to="link('MesProWorkOrder')"
      :value="summary.workOrderActiveCount"
      label="进行中的工单"
    />
    <StatItem
      :hint="`昨日 ${summary.yesterdayOutput} 件`"
      :to="link('MesProFeedback')"
      :value="summary.todayOutput"
      label="今日产量"
      suffix="件"
    />
    <StatItem
      :decimals="1"
      :hint="
        qualityRate === undefined
          ? '今天还没有检验数据'
          : `合格 ${summary.todayQualifiedQuantity}，不良 ${summary.todayUnqualifiedQuantity}`
      "
      :to="link('MesProFeedback')"
      :value="qualityRate"
      label="合格率"
      suffix="%"
    />
    <StatItem
      :hint="`停机 ${summary.machineryStop}，维护 ${summary.machineryMaintenance}`"
      :suffix="`/ ${summary.machineryTotal} 台`"
      :to="link('MesDvMachinery')"
      :value="summary.machineryProducing"
      label="运行中的设备"
    />
  </StatGroup>
</template>
