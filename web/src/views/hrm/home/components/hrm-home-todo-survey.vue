<script lang="ts" setup>
import type { HrmHrHomeTodoSurveyVO } from '@/api/hrm/home'
import { checkPermi } from '@/utils/permission'
import { HrmEmployeeStatusTab, HrmEmployeeTodoType } from '@/utils/constants'

import SurveyPanel from './survey-panel.vue'

defineOptions({ name: 'HrmHomeTodoSurvey' })

const props = defineProps<{
  survey?: HrmHrHomeTodoSurveyVO
}>()

const canQueryEmployee = checkPermi(['hrm:employee:query']) // 是否拥有员工查询权限
const canQuerySalary = checkPermi(['hrm:salary:month-record:query']) // 是否拥有薪资查询权限

/** 员工列表按待办类型与员工状态筛选 */
const getEmployeeRoute = (todoType: number, statusCategory: number | string) =>
  canQueryEmployee ? { name: 'HrmEmployee', query: { todoType, statusCategory } } : undefined

const todoItems = computed(() => {
  const survey = props.survey
  const { ACTIVE, PENDING_ENTRY, PENDING_LEAVE } = HrmEmployeeStatusTab
  return [
    {
      label: '待核算薪资',
      value: survey?.toSalaryComputeCount || 0,
      suffix: '条',
      to:
        canQuerySalary && survey?.toSalaryComputeCount
          ? { name: 'HrmSalaryMonthRecord' }
          : undefined
    },
    {
      label: '合同到期',
      value: survey?.toExpireContractCount || 0,
      suffix: '人',
      to: getEmployeeRoute(HrmEmployeeTodoType.CONTRACT_EXPIRE, ACTIVE)
    },
    {
      label: '待转正',
      value: survey?.toRegularCount || 0,
      suffix: '人',
      to: getEmployeeRoute(HrmEmployeeTodoType.REGULAR, ACTIVE)
    },
    {
      label: '待入职',
      value: survey?.toEntryCount || 0,
      suffix: '人',
      to: getEmployeeRoute(HrmEmployeeTodoType.PENDING_ENTRY, PENDING_ENTRY)
    },
    {
      label: '待离职',
      value: survey?.toLeaveCount || 0,
      suffix: '人',
      to: getEmployeeRoute(HrmEmployeeTodoType.PENDING_LEAVE, PENDING_LEAVE)
    },
    {
      label: '生日',
      value: survey?.toBirthdayCount || 0,
      suffix: '人',
      to: getEmployeeRoute(HrmEmployeeTodoType.BIRTHDAY, ACTIVE)
    }
  ]
})
</script>

<template>
  <SurveyPanel :items="todoItems" :min-width="110" title="待办提醒" />
</template>
