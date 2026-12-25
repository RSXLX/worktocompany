<script setup lang="ts">
import type { OaAnnouncementRespVO } from '@/api/oa/announcement'

import { OaAnnouncementDetail } from '@/views/oa/announcement/components'
import { getReceivedAnnouncementPage } from '@/api/oa/announcement'
import { DICT_TYPE } from '@/utils/constants'
import { getDictLabel } from '@/utils/dict'
import { formatListTime } from '@/utils/list-time'

import OaHomePanel from './oa-home-panel.vue'

defineOptions({ name: 'OaHomeAnnouncement' })

const { push } = useRouter()
const loading = ref(false) // 区块加载中
const loadError = ref(false)
const list = ref<OaAnnouncementRespVO[]>([])

const detailRef = ref<InstanceType<typeof OaAnnouncementDetail>>()

/** 优先级作为标签展示 */
function getPriorityTag(priority?: number) {
  const label = getDictLabel(DICT_TYPE.OA_PRIORITY, priority)
  return label ? { label } : undefined
}

/** 详情读取成功后同步当前列表的阅读状态 */
function handleRead(id: number) {
  const announcement = list.value.find((item) => item.id === id)
  if (announcement) {
    announcement.readStatus = true
  }
}

/** 查询当前区块数据 */
async function getList() {
  if (loading.value) {
    return
  }
  loading.value = true
  loadError.value = false
  try {
    list.value = (await getReceivedAnnouncementPage({ pageNo: 1, pageSize: 5 })).list
  } catch {
    loadError.value = true
  } finally {
    loading.value = false
  }
}

/** 初始化 */
onMounted(getList)
</script>

<template>
  <OaHomePanel title="公告通知" v-loading="loading">
    <template #actions>
      <ElButton link type="primary" @click="push('/oa/announcement/my')">更多</ElButton>
    </template>
    <div v-if="loadError" class="mb-12px text-13px text-[var(--el-color-danger)]">
      加载失败，
      <ElButton link type="primary" @click="getList">重新加载</ElButton>
    </div>
    <EmptyState v-if="!loading && !loadError && !list.length" compact title="还没有公告" />
    <div class="grid gap-4px">
      <NowRow
        v-for="item in list"
        :key="item.id"
        :fresh="!item.readStatus"
        :note="item.publisherDeptName"
        :status="item.readStatus ? undefined : { label: '未读', tone: 'new' }"
        :tag="getPriorityTag(item.priority)"
        :time="formatListTime(item.createTime)"
        :title="item.title"
        icon="lucide:megaphone"
        tone="blue"
        @click="detailRef?.open(item.id!, true)"
      />
    </div>
    <OaAnnouncementDetail ref="detailRef" @read="handleRead" />
  </OaHomePanel>
</template>
