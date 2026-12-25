<!-- 发起申请：常用业务申请与公司自定义流程 -->
<script lang="ts" setup>
import type { QuickStartEntry } from '@/config/quick-start'

import { getHomeProcessDefinitionList } from '@/api/home'
import { requestCreate } from '@/hooks/web/useCreateAction'
import { checkPermi } from '@/utils/permission'

import HomeCard from './home-card.vue'
import { QUICK_START_ENTRIES } from '@/config/quick-start'
import { useHomeCard } from './use-home-card'

defineOptions({ name: 'HomeQuickStart' })

interface Entry extends Pick<QuickStartEntry, 'key' | 'name' | 'icon' | 'tone'> {
  image?: string // 流程自己的图标
  open: () => void
}

const VISIBLE_COUNT = 8
const TONES: QuickStartEntry['tone'][] = ['blue', 'teal', 'ochre', 'violet', 'rust', 'plum']

const { hasRoute, push } = useRouter()

const entries = ref<Entry[]>([])
const expanded = ref(false)
const visibleEntries = computed(() =>
  expanded.value ? entries.value : entries.value.slice(0, VISIBLE_COUNT)
)

const { ready, failed, refresh } = useHomeCard(async () => {
  const business: Entry[] = QUICK_START_ENTRIES.filter(
    (item) => hasRoute(item.route) && checkPermi([item.permission])
  ).map((item) => ({
    ...item,
    open: () => {
      requestCreate(item.route)
      push({ name: item.route })
    }
  }))
  const keys = new Set(QUICK_START_ENTRIES.map((item) => item.key))
  const definitions = hasRoute('BpmProcessInstanceCreate')
    ? await getHomeProcessDefinitionList()
    : []
  const processes: Entry[] = definitions
    .filter((item) => !keys.has(item.key))
    .map((item, index) => ({
      key: item.key,
      name: item.name,
      icon: 'lucide:file-pen-line',
      tone: TONES[index % TONES.length],
      image: item.icon,
      open: () =>
        push({ name: 'BpmProcessInstanceCreate', query: { processDefinitionKey: item.key } })
    }))
  // 自定义流程排在前 4 个常用申请之后，保证折叠时也能看到
  entries.value = [...business.slice(0, 4), ...processes, ...business.slice(4)]
})
</script>

<template>
  <HomeCard
    v-if="!ready || failed || entries.length"
    :failed="failed"
    :ready="ready"
    route-name="BpmProcessInstanceCreate"
    title="发起申请"
    @retry="refresh"
  >
    <div class="home-quick-start">
      <button v-for="entry in visibleEntries" :key="entry.key" type="button" @click="entry.open">
        <img v-if="entry.image" :src="entry.image" alt="" />
        <IconTile v-else :icon="entry.icon" :size="38" :tone="entry.tone" />
        <span>{{ entry.name }}</span>
      </button>
    </div>
    <button
      v-if="entries.length > VISIBLE_COUNT"
      :aria-expanded="expanded"
      class="home-quick-start__more"
      type="button"
      @click="expanded = !expanded"
    >
      {{ expanded ? '收起' : `展开全部 ${entries.length} 项` }}
      <Icon :icon="expanded ? 'lucide:chevron-up' : 'lucide:chevron-down'" :size="14" />
    </button>
  </HomeCard>
</template>

<style lang="scss" scoped>
.home-quick-start {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(78px, 1fr));
  gap: 2px;

  button {
    display: grid;
    min-width: 0;
    padding: 10px 4px 9px;
    font: inherit;
    font-size: 13px;
    line-height: 18px;
    color: var(--el-text-color-regular);
    cursor: pointer;
    background: transparent;
    border: 0;
    border-radius: 10px;
    justify-items: center;
    gap: 7px;

    &:hover {
      color: var(--el-text-color-primary);
      background: var(--el-fill-color-light);
    }

    &:focus-visible {
      outline: 2px solid var(--app-focus-color);
      outline-offset: -2px;
    }
  }

  img {
    width: 38px;
    height: 38px;
    object-fit: cover;
    border-radius: 10px;
  }

  span:last-child {
    max-width: 100%;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &__more {
    display: flex;
    width: 100%;
    height: 32px;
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
    gap: 4px;

    &:hover {
      color: var(--el-text-color-primary);
      background: var(--el-fill-color-light);
    }
  }
}
</style>
