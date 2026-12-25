<script lang="ts" setup>
import type { EChartsOption } from 'echarts'
import type { HrmHrHomeSalarySurveyVO } from '@/api/hrm/home'
import { checkPermi } from '@/utils/permission'
import { formatHrmMoneyWithThousands } from '@/views/hrm/utils'

defineOptions({ name: 'HrmHomeSalarySurvey' })

const props = defineProps<{
  survey?: HrmHrHomeSalarySurveyVO
}>()

const canQuerySalary = checkPermi(['hrm:salary:month-record:query']) // 是否拥有薪资查询权限
/** 上月工资表详情；没有权限或没有工资表时不可点击 */
const salaryRoute = computed(() =>
  canQuerySalary && props.survey?.monthRecordId
    ? { name: 'HrmSalaryHistoryDetail', params: { id: props.survey.monthRecordId } }
    : undefined
)
const surveyItems = computed(() => [
  {
    label: '计薪人员',
    value: props.survey?.employeeCount || 0
  },
  {
    label: '实发工资（元）',
    value: formatHrmMoneyWithThousands(props.survey?.realPaySalary)
  }
])

const salaryDeptChartOptions = computed<EChartsOption>(() => ({
  tooltip: {
    trigger: 'item',
    formatter: '{b}：{c}%'
  },
  legend: { type: 'scroll', orient: 'vertical', right: 0, top: 'middle' },
  series: [
    {
      type: 'pie',
      radius: ['52%', '80%'],
      center: ['32%', '50%'],
      label: { show: false },
      stillShowZeroSum: false,
      data: (props.survey?.deptProportions || []).map((item) => ({
        name: item.deptName,
        value: Number((item.proportion * 100).toFixed(2))
      }))
    }
  ]
})) // 部门薪资占比图表
</script>

<template>
  <section class="mb-20px">
    <h2 class="m-0 mb-10px text-15px font-600">上月薪资</h2>
    <div class="grid gap-16px lg:grid-cols-[240px_1fr]">
      <StatGroup :min-width="200">
        <StatItem v-for="item in surveyItems" :key="item.label" :to="salaryRoute" v-bind="item" />
      </StatGroup>
      <ElCard shadow="never">
        <template #header>部门薪资占比</template>
        <Echart
          v-if="survey?.deptProportions.length"
          :height="220"
          :options="salaryDeptChartOptions"
        />
        <EmptyState v-else compact title="上月还没有核算薪资" />
      </ElCard>
    </div>
  </section>
</template>
