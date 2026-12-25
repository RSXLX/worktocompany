<!-- 人员概况：人事可见 -->
<script lang="ts" setup>
import type { HrmHrHomeEmployeeSurveyVO, HrmHrHomeTodoSurveyVO } from '@/api/hrm/home'

import { getHomeEmployeeSummary } from '@/api/home'
import { checkPermi } from '@/utils/permission'

import HomeCard from './home-card.vue'
import { useHomeCard } from './use-home-card'

defineOptions({ name: 'HomePeople' })

const canPeople = checkPermi(['hrm:home:hr-query'])

const survey = ref<HrmHrHomeEmployeeSurveyVO>()
const todo = ref<HrmHrHomeTodoSurveyVO>()

const { ready, failed, refresh } = useHomeCard(async () => {
  // 接口还会返回薪资合计，工作台不取用
  const { employeeSurvey, todoSurvey } = await getHomeEmployeeSummary()
  survey.value = employeeSurvey
  todo.value = todoSurvey
})

const rows = computed(() => [
  { name: '在职', value: survey.value?.activeCount },
  { name: '本月入职', value: survey.value?.entryThisMonthCount },
  { name: '本月离职', value: survey.value?.leaveThisMonthCount },
  { name: '待转正', value: todo.value?.toRegularCount },
  { name: '合同将到期', value: todo.value?.toExpireContractCount },
  { name: '本月生日', value: todo.value?.toBirthdayCount }
])
</script>

<template>
  <HomeCard
    v-if="canPeople && (!ready || survey?.activeCount)"
    :failed="failed"
    :ready="ready"
    :rows="2"
    route-name="HrmHrHome"
    title="人员概况"
    @retry="refresh"
  >
    <dl class="home-people">
      <div v-for="row in rows" :key="row.name">
        <dt>{{ row.name }}</dt>
        <dd>{{ row.value ?? '—' }}</dd>
      </div>
    </dl>
  </HomeCard>
</template>

<style lang="scss" scoped>
.home-people {
  display: grid;
  padding: 0 12px 6px;
  margin: 0;
  grid-template-columns: repeat(3, 1fr);
  gap: 14px 12px;

  dt {
    font-size: 12px;
    line-height: 18px;
    color: var(--el-text-color-secondary);
  }

  dd {
    margin: 0;
    font-size: 20px;
    font-weight: 600;
    line-height: 28px;
    letter-spacing: -0.01em;
    color: var(--el-text-color-primary);
  }
}
</style>
