<!-- OA 工作台 -->
<script setup lang="ts">
import { checkPermi } from '@/utils/permission'

import OaHomeSummary from './modules/oa-home-summary.vue'
import OaHomeAnnouncement from './modules/oa-home-announcement.vue'
import OaHomePlan from './modules/oa-home-plan.vue'
import OaHomeTaskStatistics from './modules/oa-home-task-statistics.vue'
import OaHomeCalendar from './modules/oa-home-calendar.vue'
import OaHomeNote from './modules/oa-home-note.vue'

defineOptions({ name: 'OaHome' })
</script>

<template>
  <div class="min-h-full">
    <!-- 各区块独立请求，首页仅负责布局 -->
    <OaHomeSummary />
    <ElRow :gutter="16">
      <ElCol :lg="16" :span="24">
        <OaHomeAnnouncement v-if="checkPermi(['oa:announcement:query'])" class="mb-16px" />
        <OaHomePlan v-if="checkPermi(['oa:plan:query'])" />
      </ElCol>
      <ElCol :lg="8" :span="24" class="lt-lg:mt-16px">
        <OaHomeTaskStatistics />
        <OaHomeCalendar v-if="checkPermi(['oa:schedule:query'])" class="mt-16px" />
        <OaHomeNote v-if="checkPermi(['oa:note:query'])" class="mt-16px" />
      </ElCol>
    </ElRow>
  </div>
</template>
