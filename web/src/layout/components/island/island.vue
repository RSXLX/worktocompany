<!--
  顶栏的浮岛：收起时是一枚黑色胶囊，显示有几件事在等你；展开为「此刻」面板
  两套外观里都是黑色。面板从胶囊的位置展开，方向键选择，回车打开，Esc 收起
-->
<script lang="ts" setup>
import type { NowItem, NowKind } from './use-now'

import { onClickOutside, useElementBounding, useEventListener, useWindowSize } from '@vueuse/core'

import { useInbox } from '@/layout/components/nav/use-inbox'
import { formatListTime } from '@/utils/list-time'

import NowDetails from './now-details.vue'
import { useNow } from './use-now'

defineOptions({ name: 'Island' })

const PANEL_WIDTH = 600
const EDGE = 8

const { t } = useI18n()
const router = useRouter()
const { todoCount, messageCount } = useInbox()
const { lists, ready, failed, refresh, readMessage } = useNow()

const visible = ref(false)
const filter = ref<NowKind | ''>('')
const cursor = ref(-1) // 键盘选中的行
const expandedKey = ref('') // 展开全文的消息

const pillRef = ref<HTMLButtonElement>()
const panelRef = ref<HTMLElement>()
const bodyRef = ref<HTMLElement>()
const detailsRef = ref<InstanceType<typeof NowDetails>>()

const { width: windowWidth } = useWindowSize()
const pill = useElementBounding(pillRef)

/** 与胶囊同一中心，超出窗口时往里收 */
const panelStyle = computed(() => {
  const width = Math.min(PANEL_WIDTH, windowWidth.value - EDGE * 2)
  const center = pill.left.value + pill.width.value / 2
  const left = Math.min(Math.max(center - width / 2, EDGE), windowWidth.value - width - EDGE)
  return {
    top: `${Math.max(pill.top.value - 4, EDGE)}px`,
    left: `${left}px`,
    width: `${width}px`,
    transformOrigin: `${center - left}px 0`
  }
})

const FILTERS: { kind: NowKind; label: string; icon: string; tone: 'rust' | 'teal' | 'blue' }[] = [
  { kind: 'approval', label: 'island.approval', icon: 'lucide:stamp', tone: 'rust' },
  { kind: 'task', label: 'island.task', icon: 'lucide:circle-check-big', tone: 'teal' },
  { kind: 'message', label: 'island.message', icon: 'lucide:bell', tone: 'blue' }
]

const items = computed((): NowItem[] =>
  filter.value ? lists[filter.value] : [...lists.message, ...lists.approval, ...lists.task]
)

const runningText = computed(() => {
  const titles = lists.mine.slice(0, 2).map((item) => item.title)
  return titles.length ? t('island.running', { count: lists.mine.length }) + titles.join('、') : ''
})

function open() {
  visible.value = true
  cursor.value = -1
  refresh()
  nextTick(() => panelRef.value?.focus())
}

function close(restoreFocus = false) {
  visible.value = false
  expandedKey.value = ''
  if (restoreFocus) {
    pillRef.value?.focus()
  }
}

/** 消息原地展开并标为已读，其余打开对应页面或详情 */
function openItem(item: NowItem) {
  if (item.kind === 'message') {
    expandedKey.value = expandedKey.value === item.key ? '' : item.key
    readMessage(item)
    return
  }
  close()
  detailsRef.value?.open(item)
}

function goPage(name: string) {
  close()
  router.push({ name })
}

function setFilter(kind: NowKind) {
  filter.value = filter.value === kind ? '' : kind
  cursor.value = -1
}

function moveCursor(step: number) {
  const count = items.value.length
  if (!count) {
    return
  }
  // 点过筛选后焦点在按钮上，移回面板，回车才会打开选中的行
  panelRef.value?.focus({ preventScroll: true })
  cursor.value = cursor.value < 0 && step < 0 ? count - 1 : (cursor.value + step + count) % count
  nextTick(() =>
    bodyRef.value?.querySelector('.now-row.is-active')?.scrollIntoView({ block: 'nearest' })
  )
}

function handleKeydown(event: KeyboardEvent) {
  if (event.key === 'Escape') {
    close(true)
  } else if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
    moveCursor(event.key === 'ArrowDown' ? 1 : -1)
  } else if (
    event.key === 'Enter' &&
    event.target === panelRef.value &&
    items.value[cursor.value]
  ) {
    openItem(items.value[cursor.value])
  } else {
    return
  }
  event.preventDefault()
}

onClickOutside(panelRef, () => close(), { ignore: [pillRef] })
useEventListener(window, 'resize', () => close())
watch(
  () => router.currentRoute.value.fullPath,
  () => close()
)
</script>

<template>
  <button
    ref="pillRef"
    :aria-expanded="visible"
    :aria-label="t('island.title')"
    class="v-island"
    type="button"
    @click="visible ? close() : open()"
  >
    <template v-if="todoCount || messageCount">
      <span v-if="todoCount" class="v-island__stat is-todo">
        <i></i>{{ t('island.approval') }}<b>{{ todoCount > 99 ? '99+' : todoCount }}</b>
      </span>
      <span v-if="messageCount" class="v-island__stat is-message">
        <i></i>{{ t('island.message') }}<b>{{ messageCount > 99 ? '99+' : messageCount }}</b>
      </span>
    </template>
    <span v-else class="v-island__stat is-idle">
      <Icon :size="14" icon="lucide:circle-check" />{{ t('island.clear') }}
    </span>
  </button>

  <NowDetails ref="detailsRef" @success="refresh" />

  <Teleport to="body">
    <Transition name="v-island">
      <section
        v-if="visible"
        ref="panelRef"
        :aria-label="t('island.title')"
        :style="panelStyle"
        class="v-island-panel app-force-dark"
        role="dialog"
        tabindex="-1"
        @keydown="handleKeydown"
      >
        <header class="v-island-panel__header">
          <h2>{{ t('island.title') }}</h2>
          <div class="v-island-panel__filters">
            <AppTag
              v-for="item in FILTERS"
              :key="item.kind"
              :active="filter === item.kind"
              :icon="item.icon"
              :tone="item.tone"
              button
              @click="setFilter(item.kind)"
            >
              {{ t(item.label) }}
              <template v-if="lists[item.kind].length">{{ lists[item.kind].length }}</template>
            </AppTag>
          </div>
          <button
            :aria-label="t('island.collapse')"
            :title="t('island.collapse')"
            class="v-island-panel__close"
            type="button"
            @click="close(true)"
          >
            <Icon :size="16" icon="lucide:chevron-up" />
          </button>
        </header>

        <div ref="bodyRef" class="v-island-panel__body">
          <p v-if="failed" class="v-island-panel__empty">
            {{ t('island.failed') }}
            <ElButton link @click="refresh">{{ t('island.retry') }}</ElButton>
          </p>
          <ElSkeleton v-else-if="!ready" :rows="4" animated class="p-14px" />
          <p v-else-if="!items.length" class="v-island-panel__empty">
            <Icon :size="26" icon="lucide:circle-check" />{{ t('island.empty') }}
          </p>
          <template v-else>
            <NowRow
              v-for="(item, index) in items"
              :key="item.key"
              :active="index === cursor"
              :expanded="item.key === expandedKey"
              :fresh="item.fresh"
              :icon="item.icon"
              :note="item.note"
              :status="item.status"
              :tag="item.tag"
              :time="formatListTime(item.time ?? item.dueTime)"
              :title="item.title"
              :tone="item.tone"
              :user="item.user"
              @click="openItem(item)"
            />
          </template>
        </div>

        <footer class="v-island-panel__footer">
          <button
            v-if="runningText && router.hasRoute('BpmProcessInstanceMy')"
            class="v-island-panel__running"
            type="button"
            @click="goPage('BpmProcessInstanceMy')"
          >
            <Icon :size="13" icon="lucide:play" /><span>{{ runningText }}</span>
          </button>
          <span v-else class="v-island-panel__keys">
            <kbd>↑</kbd><kbd>↓</kbd>{{ t('island.keySelect') }}<kbd>↵</kbd>{{ t('island.keyOpen') }}
          </span>
          <button
            v-if="router.hasRoute('MyNotifyMessage')"
            class="v-island-panel__link"
            type="button"
            @click="goPage('MyNotifyMessage')"
          >
            {{ t('island.allMessage') }}<Icon :size="14" icon="lucide:arrow-up-right" />
          </button>
          <button class="v-island-panel__link" type="button" @click="goPage('Index')">
            {{ t('nav.home') }}<Icon :size="14" icon="lucide:arrow-up-right" />
          </button>
        </footer>
      </section>
    </Transition>
  </Teleport>
</template>

<style lang="scss" scoped>
.v-island {
  display: flex;
  height: 32px;
  padding: 0 14px;
  font: inherit;
  font-size: 13px;
  font-weight: 500;
  color: #f5f5f7;
  white-space: nowrap;
  cursor: pointer;
  background: #0b0b0d;
  border: 1px solid rgb(255 255 255 / 16%);
  border-radius: 16px;
  flex: none;
  align-items: center;
  gap: 14px;
  transition:
    background-color 0.16s,
    scale 0.16s;

  &:hover {
    background: #1e1e23;
  }

  &:active {
    scale: 0.97;
  }

  &:focus-visible {
    outline: 2px solid var(--app-focus-color);
    outline-offset: 2px;
  }

  &__stat {
    display: flex;
    align-items: center;
    gap: 7px;

    i {
      width: 7px;
      height: 7px;
      background: currentcolor;
      border-radius: 50%;
      box-shadow: 0 0 0 3px color-mix(in srgb, currentcolor 26%, transparent);
    }

    b {
      font-weight: 600;
      font-variant-numeric: tabular-nums;
    }

    &.is-todo :is(i, b) {
      color: #ffb87d;
    }

    &.is-message :is(i, b) {
      color: #70c2ff;
    }

    &.is-idle .#{$elNamespace}-icon {
      color: #66d9c2;
    }
  }
}

.v-island-panel {
  position: fixed;
  z-index: 2000;
  display: flex;
  max-height: min(660px, calc(100vh - 32px));
  overflow: hidden;
  background: #0b0b0d;
  border: 1px solid rgb(255 255 255 / 16%);
  border-radius: 23px;
  box-shadow: 0 28px 80px -12px rgb(0 0 0 / 60%);
  flex-direction: column;

  &:focus {
    outline: none;
  }

  button:focus-visible {
    outline: 2px solid var(--app-focus-color);
    outline-offset: -2px;
  }

  &__header {
    display: flex;
    height: 52px;
    padding: 0 12px 0 20px;
    flex: none;
    align-items: center;
    gap: 14px;

    h2 {
      margin: 0;
      font-size: 16px;
      font-weight: 600;
    }
  }

  &__filters {
    display: flex;
    min-width: 0;
    overflow-x: auto;
    flex: 1;
    gap: 6px;
    scrollbar-width: none;
  }

  &__close {
    display: grid;
    width: 30px;
    height: 30px;
    padding: 0;
    color: rgb(255 255 255 / 78%);
    cursor: pointer;
    background: rgb(255 255 255 / 9%);
    border: 0;
    border-radius: 50%;
    flex: none;
    place-items: center;

    &:hover {
      background: rgb(255 255 255 / 17%);
    }
  }

  &__body {
    display: grid;
    min-height: 140px;
    padding: 0 9px 9px;
    overflow-y: auto;
    align-content: start;
    gap: 4px;
    overscroll-behavior: contain;
  }

  &__empty {
    display: flex;
    min-height: 170px;
    margin: 0;
    font-size: 13px;
    color: var(--el-text-color-secondary);
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 10px;
  }

  &__footer {
    display: flex;
    height: 46px;
    padding: 0 12px;
    margin: 0 9px;
    font-size: 13px;
    color: var(--el-text-color-secondary);
    border-top: 1px solid rgb(255 255 255 / 11%);
    flex: none;
    align-items: center;
    gap: 14px;
  }

  &__running,
  &__link {
    display: flex;
    padding: 4px 0;
    font: inherit;
    color: inherit;
    cursor: pointer;
    background: transparent;
    border: 0;
    align-items: center;
    gap: 4px;
  }

  &__running {
    min-width: 0;
    text-align: left;
    flex: 1;
    gap: 7px;

    span {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    &:hover {
      color: var(--el-text-color-primary);
    }
  }

  &__link {
    font-weight: 500;
    color: var(--app-link-color);
    white-space: nowrap;

    &:hover {
      color: var(--el-text-color-primary);
    }
  }

  &__keys {
    display: flex;
    flex: 1;
    align-items: center;
    gap: 5px;
    white-space: nowrap;

    kbd {
      min-width: 20px;
      padding: 0 4px;
      font-size: 11px;
      line-height: 18px;
      text-align: center;
      background: rgb(255 255 255 / 9%);
      border-radius: 5px;
    }

    kbd + kbd {
      margin-right: 3px;
    }

    kbd:last-of-type {
      margin-left: 10px;
    }
  }
}

.v-island-enter-active,
.v-island-leave-active {
  transition:
    opacity 0.18s,
    scale 0.28s cubic-bezier(0.2, 0.9, 0.25, 1);
}

.v-island-enter-from,
.v-island-leave-to {
  opacity: 0;
  scale: 0.5 0.1;
}

@media (width < 768px) {
  .v-island {
    padding: 0 11px;
    gap: 10px;
  }

  .v-island-panel__keys {
    visibility: hidden;
  }
}

@media (prefers-reduced-motion: reduce) {
  .v-island-enter-active,
  .v-island-leave-active {
    transition: none;
  }
}
</style>
