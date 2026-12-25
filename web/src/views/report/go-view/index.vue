<!-- GoView 大屏页 -->
<script lang="ts" setup>
import { IFrame } from '@/components/iframe'
import { getAccessToken, getRefreshToken } from '@/utils/auth'

defineOptions({ name: 'GoView' })

const baseUrl = import.meta.env.VITE_GOVIEW_URL
const src = baseUrl
  ? `${baseUrl}?accessToken=${getAccessToken()}&refreshToken=${getRefreshToken()}`
  : ''
</script>

<template>
  <ContentWrap :bodyStyle="{ padding: '0px' }" class="!mb-0">
    <IFrame v-if="src" :src="src" />
    <EmptyState
      v-else
      class="min-h-360px justify-center"
      description="单独部署 GoView 后，在环境变量 VITE_GOVIEW_URL 中填写它的地址"
      icon="lucide:unplug"
      title="还没有连接 GoView"
    />
  </ContentWrap>
</template>
