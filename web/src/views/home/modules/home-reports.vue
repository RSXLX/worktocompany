<!-- 工作汇报：今天的日报与本周的周报写了没有 -->
<script lang="ts" setup>
import dayjs from 'dayjs'

import { getHomeWorkReportPage } from '@/api/home'
import { requestCreate } from '@/hooks/web/useCreateAction'
import { OA_WORK_REPORT_STATUS, OA_WORK_REPORT_TYPE } from '@/utils/constants'
import { getDateRange } from '@/utils/date'
import { checkPermi } from '@/utils/permission'

import HomeCard from './home-card.vue'
import { useHomeCard } from './use-home-card'

defineOptions({ name: 'HomeReports' })

type ReportState = 'submitted' | 'draft' | 'none'

const ROUTE_NAME = 'OaWorkReport'

const { push, hasRoute } = useRouter()

const canReport = checkPermi(['oa:work-report:query']) && hasRoute(ROUTE_NAME)

const states = ref<{ name: string; state: ReportState }[]>([])

const STATE_TEXT: Record<ReportState, string> = {
  submitted: '已提交',
  draft: '草稿未提交',
  none: '还没写'
}

/** 某个周期内的汇报状态 */
async function getState(type: number, range: [string, string]): Promise<ReportState> {
  const { list } = await getHomeWorkReportPage({
    pageNo: 1,
    pageSize: 1,
    type,
    periodTime: range
  })
  if (!list.length) {
    return 'none'
  }
  return list[0].status === OA_WORK_REPORT_STATUS.DRAFT ? 'draft' : 'submitted'
}

const { ready, failed, refresh } = useHomeCard(async () => {
  const today = dayjs()
  const weekStart = today.subtract((today.day() + 6) % 7, 'day')
  const [daily, weekly] = await Promise.all([
    getState(OA_WORK_REPORT_TYPE.DAILY, getDateRange(today, today)),
    getState(OA_WORK_REPORT_TYPE.WEEKLY, getDateRange(weekStart, weekStart))
  ])
  states.value = [
    { name: '今天的日报', state: daily },
    { name: '本周的周报', state: weekly }
  ]
})

function handleOpen(state: ReportState) {
  if (state === 'none') {
    requestCreate(ROUTE_NAME)
  }
  push({ name: ROUTE_NAME })
}
</script>

<template>
  <HomeCard
    v-if="canReport"
    :failed="failed"
    :ready="ready"
    :route-name="ROUTE_NAME"
    :rows="2"
    title="工作汇报"
    @retry="refresh"
  >
    <ul class="home-reports">
      <li v-for="item in states" :key="item.name">
        <Icon
          :class="`is-${item.state}`"
          :icon="item.state === 'submitted' ? 'lucide:circle-check-big' : 'lucide:circle-dashed'"
          :size="17"
        />
        <span>{{ item.name }}</span>
        <em>{{ STATE_TEXT[item.state] }}</em>
        <ElButton v-if="item.state !== 'submitted'" size="small" @click="handleOpen(item.state)">
          {{ item.state === 'none' ? '去写' : '继续写' }}
        </ElButton>
      </li>
    </ul>
  </HomeCard>
</template>

<style lang="scss" scoped>
.home-reports {
  padding: 0;
  margin: 0;
  list-style: none;

  li {
    display: flex;
    min-height: 40px;
    padding: 4px 12px;
    font-size: 14px;
    align-items: center;
    gap: 12px;
  }

  span:not(.el-icon) {
    flex: 1;
  }

  em {
    font-size: 13px;
    font-style: normal;
    color: var(--el-text-color-secondary);
  }

  .is-submitted {
    color: var(--el-color-success);
  }

  .is-draft,
  .is-none {
    color: var(--el-text-color-placeholder);
  }
}
</style>
