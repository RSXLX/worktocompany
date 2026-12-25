<!-- Spring Boot Admin 服务监控页 -->
<script lang="ts" setup>
import { getConfigValueByKey } from '@/api/infra/config'
import { IFrame } from '@/components/iframe'

defineOptions({ name: 'InfraAdminServer' })

const loading = ref(true)
const src = ref('')

/** 初始化 */
onMounted(async () => {
  try {
    src.value = (await getConfigValueByKey('url.spring-boot-admin')) || ''
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <ContentWrap v-loading="loading" :bodyStyle="{ padding: '0px' }" class="!mb-0">
    <IFrame v-if="src" :src="src" />
    <EmptyState
      v-else-if="!loading"
      class="min-h-360px justify-center"
      description="启用服务监控后，在「配置管理」的 url.spring-boot-admin 中填写它的地址"
      icon="lucide:unplug"
      title="还没有连接 Spring Boot Admin"
    />
  </ContentWrap>
</template>
