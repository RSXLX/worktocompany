<!-- 公告：公司通知与发给我的公告 -->
<script lang="ts" setup>
import type { NoticeRespVO } from '@/api/system/notice'

import { getHomeAnnouncementPage, getHomeNoticePage } from '@/api/home'
import { CommonStatusEnum, DICT_TYPE } from '@/utils/constants'
import { formatDateTime } from '@/utils/date'
import { getDictLabel } from '@/utils/dict'
import { checkPermi } from '@/utils/permission'

import HomeCard from './home-card.vue'
import HomeRow from './home-row.vue'
import { useHomeCard } from './use-home-card'
import { useLazyDialog } from '@/hooks/web/useLazyDialog'
import { formatListTime } from '@/utils/list-time'

const OaAnnouncementDetail = defineAsyncComponent(
  () => import('@/views/oa/announcement/components/oa-announcement-detail.vue')
)

defineOptions({ name: 'HomeNotices' })

interface Row {
  key: string
  title: string
  desc: string
  time?: Date
  unread: boolean
  top: boolean
  open: () => void
}

const ROW_COUNT = 5

const canNotice = checkPermi(['system:notice:query'])
const canAnnouncement = checkPermi(['oa:announcement:query'])

const rows = ref<Row[]>([])
const unreadCount = ref(0)

const notice = ref<NoticeRespVO>() // 正在阅读的公司通知
const noticeVisible = ref(false)
const announcementDialog = useLazyDialog()

const { ready, failed, refresh } = useHomeCard(async () => {
  const page = { pageNo: 1, pageSize: ROW_COUNT }
  const [notices, announcements, unread] = await Promise.all([
    canNotice ? getHomeNoticePage({ ...page, status: CommonStatusEnum.ENABLE }) : undefined,
    canAnnouncement ? getHomeAnnouncementPage(page) : undefined,
    canAnnouncement
      ? getHomeAnnouncementPage({ pageNo: 1, pageSize: 1, readStatus: false })
      : undefined
  ])
  unreadCount.value = unread?.total ?? 0
  rows.value = [
    ...(announcements?.list ?? []).map((item) => ({
      key: `announcement-${item.id}`,
      title: item.title,
      desc: [
        getDictLabel(DICT_TYPE.OA_ANNOUNCEMENT_TYPE, item.type),
        item.publisherDeptName ?? item.publisherUserName
      ]
        .filter(Boolean)
        .join(' · '),
      time: item.createTime,
      unread: item.readStatus === false,
      top: item.top,
      open: () => announcementDialog.open(item.id, true)
    })),
    ...(notices?.list ?? []).map((item) => ({
      key: `notice-${item.id}`,
      title: item.title,
      desc: `公司${getDictLabel(DICT_TYPE.SYSTEM_NOTICE_TYPE, item.type) || '通知'}`,
      time: item.createTime,
      unread: false,
      top: false,
      open: () => {
        notice.value = item
        noticeVisible.value = true
      }
    }))
  ]
    .sort((a, b) => Number(b.top) - Number(a.top) || Number(b.time) - Number(a.time))
    .slice(0, ROW_COUNT)
})
</script>

<template>
  <HomeCard
    v-if="canNotice || canAnnouncement"
    :failed="failed"
    :ready="ready"
    route-name="OaAnnouncementMy"
    title="公告"
    @retry="refresh"
  >
    <template v-if="unreadCount" #extra>
      <span class="text-13px text-[var(--app-accent-color)]">{{ unreadCount }} 条未读</span>
    </template>
    <ul v-if="rows.length">
      <HomeRow
        v-for="row in rows"
        :key="row.key"
        :desc="row.desc"
        :strong="row.unread"
        :title="row.title"
        @click="row.open"
      >
        <template #lead>
          <i :class="{ 'is-unread': row.unread }" class="home-notices__dot"></i>
        </template>
        <Icon v-if="row.top" :size="13" icon="lucide:pin" title="置顶" />
        <time>{{ formatListTime(row.time) }}</time>
      </HomeRow>
    </ul>
    <EmptyState v-else compact icon="lucide:megaphone" title="暂无公告" />

    <Dialog v-model="noticeVisible" :title="notice?.title" width="640px">
      <p class="mb-14px text-13px text-[var(--el-text-color-secondary)]">
        {{ formatDateTime(notice?.createTime) }}
      </p>
      <!-- 内容由管理员在通知公告中编辑 -->
      <div v-dompurify-html="notice?.content ?? ''" class="rich-text"></div>
    </Dialog>
    <OaAnnouncementDetail
      v-if="announcementDialog.mounted"
      :ref="announcementDialog.setRef"
      @read="refresh"
    />
  </HomeCard>
</template>

<style lang="scss" scoped>
.home-notices__dot {
  width: 6px;
  height: 6px;
  background: var(--el-border-color);
  border-radius: 50%;
  flex: none;

  &.is-unread {
    background: var(--app-accent-color);
  }
}
</style>
