<!--
  工作台：每天打开的第一页
  1. 每张卡片自己判断权限、自己加载；没有权限时不渲染，布局自动补齐
  2. 组件名与路由名保持 Index：页面缓存按名称匹配
-->
<script lang="ts" setup>
import HomeDocuments from './modules/home-documents.vue'
import HomeHeader from './modules/home-header.vue'
import HomeNotices from './modules/home-notices.vue'
import HomeNow from './modules/home-now.vue'
import HomeOverview from './modules/home-overview.vue'
import HomePeople from './modules/home-people.vue'
import HomeQuickStart from './modules/home-quick-start.vue'
import HomeReports from './modules/home-reports.vue'
import HomeSchedule from './modules/home-schedule.vue'
import HomeTeam from './modules/home-team.vue'

defineOptions({ name: 'Index' })

const overviewRef = ref<InstanceType<typeof HomeOverview>>()
</script>

<template>
  <div class="home">
    <HomeHeader @clocked="overviewRef?.refresh()" />
    <HomeOverview ref="overviewRef" />
    <div class="home__columns">
      <div class="home__main">
        <HomeNow />
        <HomeNotices />
        <HomeTeam />
      </div>
      <div class="home__side">
        <HomeSchedule />
        <HomeQuickStart />
        <HomeReports />
        <HomeDocuments />
        <HomePeople />
      </div>
    </div>
  </div>
</template>

<style lang="scss" scoped>
.home {
  display: grid;
  max-width: 1280px;
  margin: 0 auto;
  container-type: inline-size;
  gap: 16px;

  &__columns {
    display: grid;
    grid-template-columns: minmax(0, 1.7fr) minmax(300px, 1fr);
    align-items: start;
    gap: 16px;
  }

  &__main,
  &__side {
    display: grid;
    min-width: 0;
    gap: 16px;
  }
}

@container (width < 860px) {
  .home__columns {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
