<!-- 最近浏览的知识库文档 -->
<script lang="ts" setup>
import type { PmsKnowledgeInteractionItemRespVO } from '@/api/pms/kb/interaction/types'

import { getHomeRecentDocuments } from '@/api/home'
import { PmsKnowledgeObjectType } from '@/utils/constants'
import { checkPermi } from '@/utils/permission'

import HomeCard from './home-card.vue'
import HomeRow from './home-row.vue'
import { useHomeCard } from './use-home-card'
import { formatListTime } from '@/utils/list-time'

defineOptions({ name: 'HomeDocuments' })

const ROW_COUNT = 5

const { push } = useRouter()

const canDocument = checkPermi(['pms:kb:library:query'])

const list = ref<PmsKnowledgeInteractionItemRespVO[]>([])

const { ready, failed, refresh } = useHomeCard(async () => {
  const data = await getHomeRecentDocuments()
  list.value = [...data.todayItems, ...data.yesterdayItems, ...data.recent30DayItems].slice(
    0,
    ROW_COUNT
  )
})

const getIcon = (type: number) => {
  switch (type) {
    case PmsKnowledgeObjectType.LIBRARY:
      return 'lucide:book-open'
    case PmsKnowledgeObjectType.FOLDER:
      return 'lucide:folder'
    case PmsKnowledgeObjectType.DOCUMENT:
      return 'lucide:file-text'
    default:
      return 'lucide:paperclip'
  }
}

function openItem(item: PmsKnowledgeInteractionItemRespVO) {
  if (item.type === PmsKnowledgeObjectType.DOCUMENT) {
    push({
      name: 'PmsKnowledgeDocumentDetail',
      params: { libraryId: item.libraryId, documentId: item.documentId ?? item.entityId }
    })
  } else if (item.folderId) {
    push({
      name: 'PmsKnowledgeFolderDetail',
      params: { libraryId: item.libraryId, folderId: item.folderId }
    })
  } else {
    push({ name: 'PmsKnowledgeLibraryDetail', params: { libraryId: item.libraryId } })
  }
}
</script>

<template>
  <HomeCard
    v-if="canDocument"
    :failed="failed"
    :ready="ready"
    route-name="PmsKnowledgeRecent"
    title="最近文档"
    @retry="refresh"
  >
    <ul v-if="list.length">
      <HomeRow
        v-for="item in list"
        :key="item.id"
        :desc="item.libraryName"
        :title="item.name"
        @click="openItem(item)"
      >
        <template #lead>
          <IconTile :icon="getIcon(item.type)" :size="30" />
        </template>
        <time>{{ formatListTime(item.createTime) }}</time>
      </HomeRow>
    </ul>
    <EmptyState v-else compact icon="lucide:file-text" title="最近没有浏览文档" />
  </HomeCard>
</template>
