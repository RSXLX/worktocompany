<!-- 此刻：待审批、到期的任务、我发起还在审批的，与顶栏浮岛同一份数据 -->
<script lang="ts" setup>
import type { NowKind } from '@/layout/components/island'
import type { IconTone } from '@/components/icon-tile'

import { useNow } from '@/layout/components/island'
import NowDetails from '@/layout/components/island/now-details.vue'
import { formatListTime } from '@/utils/list-time'

import HomeCard from './home-card.vue'
import { useHomeCard } from './use-home-card'

defineOptions({ name: 'HomeNow' })

type TabKey = 'all' | Exclude<NowKind, 'message'>

const ROW_COUNT = 8

const { lists, failed, ready, refresh } = useNow()
useHomeCard(refresh) // 只用它的加载时机：进入与切回工作台时刷新

const TABS: { key: TabKey; label: string; icon: string; tone: IconTone; route?: string }[] = [
  { key: 'all', label: '全部', icon: 'lucide:layers', tone: 'violet' },
  { key: 'approval', label: '待审批', icon: 'lucide:stamp', tone: 'rust', route: 'BpmTodoTask' },
  { key: 'task', label: '任务', icon: 'lucide:circle-check-big', tone: 'teal', route: 'OaTaskMy' },
  {
    key: 'mine',
    label: '我发起的',
    icon: 'lucide:send',
    tone: 'blue',
    route: 'BpmProcessInstanceMy'
  }
]

const active = ref<TabKey>('all')
const expanded = ref(false)
const current = computed(() => TABS.find((item) => item.key === active.value)!)

const getItems = (key: TabKey) =>
  key === 'all' ? [...lists.approval, ...lists.task, ...lists.mine] : lists[key]
const items = computed(() => getItems(active.value))
const visibleItems = computed(() =>
  expanded.value ? items.value : items.value.slice(0, ROW_COUNT)
)

function handleTab(key: TabKey) {
  active.value = key
  expanded.value = false
}

const detailsRef = ref<InstanceType<typeof NowDetails>>()
</script>

<template>
  <HomeCard
    :failed="failed"
    :ready="ready"
    :route-name="current.route"
    :rows="8"
    title="此刻"
    @retry="refresh"
  >
    <template #tabs>
      <div class="home-now__tabs">
        <AppTag
          v-for="tab in TABS"
          :key="tab.key"
          :active="active === tab.key"
          :icon="tab.icon"
          :tone="tab.tone"
          button
          @click="handleTab(tab.key)"
        >
          {{ tab.label }}
          <template v-if="getItems(tab.key).length">{{ getItems(tab.key).length }}</template>
        </AppTag>
      </div>
    </template>
    <div v-if="items.length" class="home-now__list">
      <NowRow
        v-for="item in visibleItems"
        :key="item.key"
        :icon="item.icon"
        :note="item.note"
        :status="item.status"
        :tag="item.tag"
        :time="formatListTime(item.time ?? item.dueTime)"
        :title="item.title"
        :tone="item.tone"
        :user="item.user"
        @click="detailsRef?.open(item)"
      />
    </div>
    <EmptyState v-else compact icon="lucide:circle-check-big" title="手上没有等你处理的事" />
    <button
      v-if="items.length > ROW_COUNT"
      :aria-expanded="expanded"
      class="home-now__more"
      type="button"
      @click="expanded = !expanded"
    >
      {{ expanded ? '收起' : `还有 ${items.length - ROW_COUNT} 件` }}
      <Icon :icon="expanded ? 'lucide:chevron-up' : 'lucide:chevron-down'" :size="14" />
    </button>
    <NowDetails ref="detailsRef" @success="refresh" />
  </HomeCard>
</template>

<style lang="scss" scoped>
.home-now {
  &__tabs {
    display: flex;
    padding: 4px 20px 10px;
    overflow-x: auto;
    gap: 6px;
    scrollbar-width: none;
  }

  &__list {
    display: grid;
    gap: 2px;
  }

  &__more {
    display: flex;
    width: 100%;
    height: 38px;
    margin-top: 4px;
    font: inherit;
    font-size: 13px;
    color: var(--el-text-color-secondary);
    cursor: pointer;
    background: transparent;
    border: 0;
    border-radius: var(--app-radius);
    align-items: center;
    justify-content: center;
    gap: 5px;

    &:hover {
      color: var(--el-text-color-primary);
      background: var(--el-fill-color-light);
    }
  }
}
</style>
