<!-- 日程：本周日期条与所选日期的安排，含我预定的会议室 -->
<script lang="ts" setup>
import dayjs from 'dayjs'

import { getHomeMeetingPage, getHomeSchedulePage } from '@/api/home'
import { BpmProcessInstanceStatus, OA_PRIORITY } from '@/utils/constants'
import { getDateRange } from '@/utils/date'
import { getAllPageItems } from '@/utils'
import { checkPermi } from '@/utils/permission'
import { OA_WEEKDAY_NAMES } from '@/views/oa/utils'

import HomeCard from './home-card.vue'
import { useHomeCard } from './use-home-card'
import { useLazyDialog } from '@/hooks/web/useLazyDialog'

const OaScheduleForm = defineAsyncComponent(
  () => import('@/views/oa/schedule/components/oa-schedule-form.vue')
)
const OaScheduleDetail = defineAsyncComponent(
  () => import('@/views/oa/schedule/components/oa-schedule-detail.vue')
)

defineOptions({ name: 'HomeSchedule' })

interface Item {
  key: string
  id?: number // 日程编号，会议没有
  title: string
  begin: dayjs.Dayjs
  end: dayjs.Dayjs
  place?: string
  important: boolean
}

const DATE_FORMAT = 'YYYY-MM-DD'

const { hasRoute, push } = useRouter()

const canSchedule = checkPermi(['oa:schedule:query'])
const canCreate = checkPermi(['oa:schedule:create'])
const canMeeting = checkPermi(['oa:meeting-room-booking:query'])

const today = ref(dayjs().format(DATE_FORMAT))
const selected = ref(today.value)
const items = ref<Item[]>([])

const weekStart = computed(() => {
  const date = dayjs(today.value)
  return date.subtract((date.day() + 6) % 7, 'day')
})
const days = computed(() =>
  Array.from({ length: 7 }, (_, index) => {
    const date = weekStart.value.add(index, 'day')
    const key = date.format(DATE_FORMAT)
    return {
      key,
      week: OA_WEEKDAY_NAMES[date.day()].slice(1),
      label: date.format('M月D日') + ' ' + OA_WEEKDAY_NAMES[date.day()],
      date: date.date(),
      count: getDayItems(key).length
    }
  })
)

/** 与某天相交的安排，跨天的每天都显示 */
function getDayItems(date: string) {
  const begin = dayjs(date)
  const end = begin.endOf('day')
  return items.value.filter((item) => item.begin.isBefore(end) && item.end.isAfter(begin))
}
const dayItems = computed(() => getDayItems(selected.value))

const { ready, failed, refresh } = useHomeCard(async () => {
  const current = dayjs().format(DATE_FORMAT)
  if (current !== today.value) {
    today.value = current
    selected.value = current
  }
  const range = getDateRange(weekStart.value, weekStart.value.add(6, 'day'))
  const [schedules, meetings] = await Promise.all([
    canSchedule
      ? getAllPageItems((pageNo, pageSize) =>
          getHomeSchedulePage({ pageNo, pageSize, overlapTime: range })
        )
      : [],
    // 会议是附加信息，失败时只显示日程
    canMeeting
      ? getHomeMeetingPage({
          pageNo: 1,
          pageSize: 50,
          startTime: range,
          status: BpmProcessInstanceStatus.APPROVE
        })
          .then((data) => data.list)
          .catch(() => [])
      : []
  ])
  items.value = [
    ...schedules.map((item) => ({
      key: `schedule-${item.id}`,
      id: item.id,
      title: item.title,
      begin: dayjs(item.startTime),
      end: dayjs(item.endTime ?? item.startTime),
      important: item.priority > OA_PRIORITY.NORMAL
    })),
    ...meetings.map((item) => ({
      key: `meeting-${item.id}`,
      title: item.title ?? '会议',
      begin: dayjs(item.startTime),
      end: dayjs(item.endTime),
      place: item.roomName,
      important: false
    }))
  ].sort((a, b) => a.begin.valueOf() - b.begin.valueOf())
})

/** 时间段文字；跨天的安排按所选日期显示「全天」「至」 */
function formatPeriod(item: Item) {
  const begin = dayjs(selected.value)
  const startsToday = !item.begin.isBefore(begin)
  const endsToday = !item.end.isAfter(begin.endOf('day'))
  if (startsToday && endsToday) {
    return `${item.begin.format('HH:mm')} – ${item.end.format('HH:mm')}`
  }
  if (startsToday) return `${item.begin.format('HH:mm')} 开始`
  if (endsToday) return `${item.end.format('HH:mm')} 结束`
  return '全天'
}

const formDialog = useLazyDialog()
const detailDialog = useLazyDialog()

function handleOpen(item: Item) {
  if (item.id) {
    detailDialog.open(item.id)
  } else if (hasRoute('OaMeetingRoomBooking')) {
    push({ name: 'OaMeetingRoomBooking' })
  }
}
</script>

<template>
  <HomeCard
    v-if="canSchedule"
    :failed="failed"
    :ready="ready"
    :rows="4"
    route-name="OaScheduleCalendar"
    title="日程"
    @retry="refresh"
  >
    <template v-if="canCreate" #extra>
      <ElButton aria-label="新建日程" text title="新建日程" @click="formDialog.open()">
        <Icon icon="lucide:plus" />
      </ElButton>
    </template>

    <div class="home-schedule__week">
      <button
        v-for="day in days"
        :key="day.key"
        :aria-label="day.label"
        :aria-pressed="selected === day.key"
        :class="{ 'is-active': selected === day.key, 'is-today': today === day.key }"
        type="button"
        @click="selected = day.key"
      >
        <span>{{ day.week }}</span>
        <strong>{{ day.date }}</strong>
        <i :class="{ 'is-visible': day.count }"></i>
      </button>
    </div>

    <ul v-if="dayItems.length" class="home-schedule__list">
      <li v-for="item in dayItems" :key="item.key">
        <button type="button" @click="handleOpen(item)">
          <time>{{ formatPeriod(item) }}</time>
          <span :class="{ 'is-important': item.important }">
            {{ item.title }}
            <small v-if="item.place">{{ item.place }}</small>
          </span>
        </button>
      </li>
    </ul>
    <EmptyState
      v-else
      :title="selected === today ? '今天没有安排' : '这一天没有安排'"
      compact
      icon="lucide:calendar"
    />

    <OaScheduleForm v-if="formDialog.mounted" :ref="formDialog.setRef" @success="refresh" />
    <OaScheduleDetail
      v-if="detailDialog.mounted"
      :ref="detailDialog.setRef"
      @edit="formDialog.open"
    />
  </HomeCard>
</template>

<style lang="scss" scoped>
.home-schedule {
  &__week {
    display: grid;
    padding: 0 8px 8px;
    grid-template-columns: repeat(7, 1fr);
    gap: 2px;

    button {
      display: grid;
      padding: 6px 0 5px;
      font: inherit;
      color: var(--el-text-color-secondary);
      cursor: pointer;
      background: transparent;
      border: 0;
      border-radius: var(--app-radius);
      justify-items: center;
      gap: 2px;

      &:hover {
        background: var(--el-fill-color-light);
      }

      &:focus-visible {
        outline: 2px solid var(--app-focus-color);
        outline-offset: -2px;
      }

      &.is-today strong {
        color: var(--app-accent-color);
      }

      &.is-active {
        color: var(--app-on-primary);
        background: var(--el-color-primary);

        strong {
          color: inherit;
        }
      }
    }

    span {
      font-size: 12px;
      line-height: 16px;
    }

    strong {
      font-size: 15px;
      font-variant-numeric: tabular-nums;
      font-weight: 500;
      line-height: 20px;
      color: var(--el-text-color-primary);
    }

    i {
      width: 4px;
      height: 4px;
      border-radius: 50%;

      &.is-visible {
        background: currentcolor;
      }
    }
  }

  &__list {
    padding: 0;
    margin: 0;
    list-style: none;

    button {
      display: grid;
      width: 100%;
      padding: 8px 12px;
      font: inherit;
      font-size: 14px;
      line-height: 20px;
      color: var(--el-text-color-primary);
      text-align: left;
      cursor: pointer;
      background: transparent;
      border: 0;
      border-radius: var(--app-radius);
      grid-template-columns: 96px minmax(0, 1fr);
      gap: 12px;

      &:hover {
        background: var(--el-fill-color-light);
      }
    }

    time {
      font-size: 13px;
      font-variant-numeric: tabular-nums;
      color: var(--el-text-color-secondary);
      white-space: nowrap;
    }

    span {
      position: relative;
      padding-left: 12px;

      &::before {
        position: absolute;
        top: 3px;
        bottom: 3px;
        left: 0;
        width: 3px;
        background: var(--app-chart-1);
        border-radius: 2px;
        content: '';
      }

      &.is-important::before {
        background: var(--app-chart-2);
      }
    }

    small {
      display: block;
      font-size: 12px;
      line-height: 18px;
      color: var(--el-text-color-secondary);
    }
  }
}
</style>
