<!-- 待办事项页 -->
<script lang="ts" setup>
import { getFollowClueCount } from '@/api/crm/clue'
import { getAuditContractCount, getRemindContractCount } from '@/api/crm/contract'
import {
  getFollowCustomerCount,
  getPutPoolRemindCustomerCount,
  getTodayContactCustomerCount
} from '@/api/crm/customer'
import { getAuditReceivableCount } from '@/api/crm/receivable'
import { getReceivablePlanRemindCount } from '@/api/crm/receivable/plan'

import ClueFollowList from './modules/clue-follow-list.vue'
import ContractAuditList from './modules/contract-audit-list.vue'
import ContractRemindList from './modules/contract-remind-list.vue'
import CustomerFollowList from './modules/customer-follow-list.vue'
import CustomerPutPoolRemindList from './modules/customer-put-pool-remind-list.vue'
import CustomerTodayContactList from './modules/customer-today-contact-list.vue'
import ReceivableAuditList from './modules/receivable-audit-list.vue'
import ReceivablePlanRemindList from './modules/receivable-plan-remind-list.vue'

defineOptions({ name: 'CrmBacklog' })

const leftMenu = ref('customerTodayContact') // 当前选中的待办菜单

const clueFollowCount = ref(0)
const customerFollowCount = ref(0)
const customerPutPoolRemindCount = ref(0)
const customerTodayContactCount = ref(0)
const contractAuditCount = ref(0)
const contractRemindCount = ref(0)
const receivableAuditCount = ref(0)
const receivablePlanRemindCount = ref(0)

const leftSides = ref([
  {
    name: '今日需联系客户',
    menu: 'customerTodayContact',
    count: customerTodayContactCount
  },
  {
    name: '分配给我的线索',
    menu: 'clueFollow',
    count: clueFollowCount
  },
  {
    name: '分配给我的客户',
    menu: 'customerFollow',
    count: customerFollowCount
  },
  {
    name: '待进入公海的客户',
    menu: 'customerPutPoolRemind',
    count: customerPutPoolRemindCount
  },
  {
    name: '待审核合同',
    menu: 'contractAudit',
    count: contractAuditCount
  },
  {
    name: '待审核回款',
    menu: 'receivableAudit',
    count: receivableAuditCount
  },
  {
    name: '待回款提醒',
    menu: 'receivablePlanRemind',
    count: receivablePlanRemindCount
  },
  {
    name: '即将到期的合同',
    menu: 'contractRemind',
    count: contractRemindCount
  }
])

/** 切换待办菜单 */
function handleSideClick(item: { menu: string }) {
  leftMenu.value = item.menu
}

/** 加载各类待办数量 */
function getCount() {
  getTodayContactCustomerCount().then((count) => (customerTodayContactCount.value = count))
  getPutPoolRemindCustomerCount().then((count) => (customerPutPoolRemindCount.value = count))
  getFollowCustomerCount().then((count) => (customerFollowCount.value = count))
  getFollowClueCount().then((count) => (clueFollowCount.value = count))
  getAuditContractCount().then((count) => (contractAuditCount.value = count))
  getRemindContractCount().then((count) => (contractRemindCount.value = count))
  getAuditReceivableCount().then((count) => (receivableAuditCount.value = count))
  getReceivablePlanRemindCount().then((count) => (receivablePlanRemindCount.value = count))
}

/** 激活时刷新数量 */
onActivated(getCount)

/** 初始化 */
onMounted(getCount)
</script>

<template>
  <div class="grid gap-20px lg:grid-cols-[220px_minmax(0,1fr)]">
    <nav class="backlog-nav" aria-label="待办类型">
      <button
        v-for="item in leftSides"
        :key="item.menu"
        :aria-current="leftMenu === item.menu || undefined"
        type="button"
        @click="handleSideClick(item)"
      >
        <span>{{ item.name }}</span>
        <em v-if="item.count > 0">{{ item.count > 99 ? '99+' : item.count }}</em>
      </button>
    </nav>
    <div class="min-w-0">
      <CustomerTodayContactList v-if="leftMenu === 'customerTodayContact'" />
      <ClueFollowList v-if="leftMenu === 'clueFollow'" />
      <ContractAuditList v-if="leftMenu === 'contractAudit'" />
      <ReceivableAuditList v-if="leftMenu === 'receivableAudit'" />
      <ContractRemindList v-if="leftMenu === 'contractRemind'" />
      <CustomerFollowList v-if="leftMenu === 'customerFollow'" />
      <CustomerPutPoolRemindList v-if="leftMenu === 'customerPutPoolRemind'" />
      <ReceivablePlanRemindList v-if="leftMenu === 'receivablePlanRemind'" />
    </div>
  </div>
</template>

<style lang="scss" scoped>
.backlog-nav {
  display: grid;
  align-content: start;
  gap: 2px;

  button {
    display: flex;
    height: 38px;
    padding: 0 12px;
    font: inherit;
    font-size: 14px;
    color: var(--el-text-color-regular);
    text-align: left;
    cursor: pointer;
    background: transparent;
    border: 0;
    border-radius: var(--app-radius);
    align-items: center;
    gap: 8px;

    &:hover {
      background: var(--el-fill-color-light);
    }

    &[aria-current] {
      font-weight: 500;
      color: var(--el-text-color-primary);
      background: var(--el-fill-color);
    }

    &:focus-visible {
      outline: 2px solid var(--app-focus-color);
      outline-offset: -2px;
    }
  }

  span {
    flex: 1;
  }

  em {
    min-width: 20px;
    padding: 0 6px;
    font-size: 12px;
    font-style: normal;
    line-height: 20px;
    color: var(--app-tone-2);
    text-align: center;
    background: color-mix(in srgb, var(--app-tone-2) 16%, transparent);
    border-radius: 10px;
  }
}
</style>
