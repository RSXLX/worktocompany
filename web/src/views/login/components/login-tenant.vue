<!--
  公司（租户）选择
  只有一家公司时不显示，但字段始终在表单里：提交前要用它校验并确定请求所属的公司
-->
<script lang="ts" setup>
import type { TenantRespVO } from '@/api/system/tenant'

defineOptions({ name: 'LoginTenant' })

const props = defineProps<{ list: TenantRespVO[] }>()

const tenantId = defineModel<number>()

const { t } = useI18n()

const tenantEnable = import.meta.env.VITE_APP_TENANT_ENABLE === 'true'
const visible = computed(() => props.list.length > 1 || (props.list.length > 0 && !tenantId.value))
</script>

<template>
  <ElFormItem v-if="tenantEnable" v-show="visible" :label="t('login.tenant')" prop="tenantId">
    <ElSelect v-model="tenantId" :placeholder="t('login.tenantPlaceholder')" filterable>
      <ElOption v-for="item in list" :key="item.id" :label="item.name" :value="item.id" />
    </ElSelect>
  </ElFormItem>
</template>
