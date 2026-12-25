<!-- 排班日历页 -->
<script lang="ts" setup>
import TeamView from './modules/team-view.vue'
import TypeView from './modules/type-view.vue'
import UserView from './modules/user-view.vue'

defineOptions({ name: 'MesCalCalendar' })

const activeTab = ref('type')
</script>

<template>
  <ContentWrap>
    <ElTabs v-model="activeTab" type="border-card">
      <ElTabPane label="按分类" name="type">
        <TypeView />
      </ElTabPane>
      <ElTabPane label="按班组" name="team">
        <TeamView />
      </ElTabPane>
      <ElTabPane label="按个人" name="user">
        <UserView />
      </ElTabPane>
    </ElTabs>
  </ContentWrap>
</template>
