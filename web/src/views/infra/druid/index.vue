<!-- Druid 数据库监控页 -->
<script lang="ts" setup>
import { getConfigValueByKey } from '@/api/infra/config'
import { IFrame } from '@/components/iframe'

defineOptions({ name: 'InfraDruid' })

const loading = ref(true)
const url = ref(import.meta.env.VITE_BASE_URL + '/druid/index.html')

/** 初始化 */
onMounted(async () => {
  try {
    const data = await getConfigValueByKey('url.druid')
    if (data && data.length > 0) {
      url.value = data
    }
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <ContentWrap :bodyStyle="{ padding: '0px' }" class="!mb-0">
    <IFrame v-if="!loading" v-loading="loading" :src="url" />
  </ContentWrap>
</template>
