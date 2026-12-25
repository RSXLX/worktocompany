<!-- 客户限制配置页 -->
<script lang="ts" setup>
import { LimitConfType } from '@/utils/constants'

import CustomerLimitConfigList from './modules/list.vue'

defineOptions({ name: 'CrmCustomerLimitConfig' })
</script>

<template>
  <!-- 列表 -->
  <ContentWrap>
    <ElTabs>
      <ElTabPane label="拥有客户数限制">
        <CustomerLimitConfigList :confType="LimitConfType.CUSTOMER_QUANTITY_LIMIT" />
      </ElTabPane>
      <ElTabPane label="锁定客户数限制">
        <CustomerLimitConfigList :confType="LimitConfType.CUSTOMER_LOCK_LIMIT" />
      </ElTabPane>
    </ElTabs>
  </ContentWrap>
</template>
