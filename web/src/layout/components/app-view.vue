<!-- 内容区：页头与当前页面 -->
<script lang="ts" setup>
import { Footer } from '@/layout/components/footer'
import { PageHeader } from '@/layout/components/page-header'
import { useAppStore } from '@/store/modules/app'
import { useTagsViewStore } from '@/store/modules/tagsView'

defineOptions({ name: 'AppView' })

const appStore = useAppStore()
const tagsViewStore = useTagsViewStore()

const getCaches = computed((): string[] => tagsViewStore.getCachedViews)

const routerAlive = ref(true)
/** 无感刷新，防止出现页面闪烁白屏 */
function reload() {
  routerAlive.value = false
  nextTick(() => (routerAlive.value = true))
}
provide('reload', reload)
</script>

<template>
  <!-- 不加 position: relative：聊天、AI 对话等页面以外层滚动容器定位，占满内容区 -->
  <section :aria-busy="appStore.getPageLoading" class="v-app-view">
    <PageHeader />
    <router-view v-if="routerAlive">
      <template #default="{ Component, route }">
        <keep-alive :include="getCaches">
          <component :is="Component" :key="route.meta.viewKey || route.fullPath" />
        </keep-alive>
      </template>
    </router-view>
  </section>
  <Footer v-if="appStore.getFooter" />
</template>

<style lang="scss" scoped>
.v-app-view {
  // 页头占用的高度，以及页面内容可用的高度：需要占满一屏的页面取 --app-page-height
  --app-page-header-height: 0px;
  --app-page-height: calc(
    var(--app-main-height) - var(--app-page-header-height) - var(--app-content-padding) * 2
  );

  width: 100%;
  min-height: calc(var(--app-main-height) - var(--app-footer-height));
  padding: var(--app-content-padding);
  box-sizing: border-box;

  &:has(> .v-page-header) {
    --app-page-header-height: 50px;
  }

  &:has(> .v-page-header .v-page-header__crumbs) {
    --app-page-header-height: 70px;
  }
}
</style>
