<script setup lang="ts">
import { ref } from 'vue'

import { useThemeStore } from '@/store'
import FgTabbar from '@/tabbar/index.vue'

import { isPageTabbar, tabbarStore } from './tabbar/store'
import { currRoute } from './utils'

const themeStore = useThemeStore()

const isCurrentPageTabbar = ref(true)

onShow(() => {
  themeStore.applyTheme()
  tabbarStore.syncCurIdxByCurrentPageAsync()
  const { path } = currRoute()
  // “蜡笔小开心”提到本地是 '/pages/index/index'，线上是 '/' 导致线上 tabbar 不见了
  // 所以这里需要判断一下，如果是 '/' 就当做首页，也要显示 tabbar
  if (path === '/') {
    isCurrentPageTabbar.value = true
  } else {
    isCurrentPageTabbar.value = isPageTabbar(path)
  }
})
</script>

<template>
  <!-- 深浅色由 app-theme-* 切换变量，组件库固定用它的 light 语义 -->
  <wd-config-provider
    :custom-class="`app-theme-${themeStore.theme}`"
    :tag="{ variant: 'light' }"
    theme="light"
  >
    <KuRootView />

    <FgTabbar v-if="isCurrentPageTabbar" />
    <wd-toast />
    <wd-dialog />
  </wd-config-provider>
</template>
