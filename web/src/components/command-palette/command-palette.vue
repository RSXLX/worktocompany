<!-- 命令面板：Ctrl/⌘ + K 打开，按名称、拼音首字母或路径查找页面，也可执行常用操作 -->
<script lang="ts" setup>
import type { NavNode } from '@/layout/components/nav'

import { useEventListener, useLocalStorage } from '@vueuse/core'

import { useLockScreen } from '@/hooks/web/useLockScreen'
import { useLogout } from '@/hooks/web/useLogout'
import { useNav } from '@/layout/components/nav'
import { useSetting } from '@/layout/components/setting'
import { useAppStore } from '@/store/modules/app'
import { openWindow } from '@/utils/window'

import { getPinyinInitials } from './pinyin'
import { useCommandPalette } from './use-command-palette'

defineOptions({ name: 'CommandPalette' })

interface PaletteItem {
  key: string
  title: string
  hint?: string // 所在菜单
  icon: string
  initials: string
  path?: string
  run: () => unknown
  runInNewTab?: () => unknown
}

const MAX_RECENT = 6
const MAX_RESULT = 40

const { t } = useI18n()
const router = useRouter()
const appStore = useAppStore()
const { visible, shortcut } = useCommandPalette()
const { roots, pinned, activeKey, getHref, openNode } = useNav()
const { openSetting } = useSetting()
const { openLockDialog } = useLockScreen()
const { logout } = useLogout()

const hideSetting = import.meta.env.VITE_HIDE_GLOBAL_SETTING === 'true'
const keyword = ref('')
const activeIndex = ref(0)
const listRef = ref<HTMLElement>()
const inputRef = ref<HTMLInputElement>()

const createPage = (node: NavNode, parents: NavNode[]): PaletteItem => ({
  key: node.key,
  title: node.title,
  hint: parents.map((item) => item.title).join(' / '),
  icon: node.icon || parents.findLast((item) => item.icon)?.icon || 'lucide:file',
  initials: getPinyinInitials(node.title),
  path: node.key,
  run: () => openNode(node),
  runInNewTab: () => openWindow(getHref(node) || '/', { noopener: true })
})

/** 全部页面：固定入口与菜单中的页面，相同页面只保留一个 */
const pages = computed(() => {
  const map = new Map<string, PaletteItem>()
  const walk = (nodes: NavNode[], parents: NavNode[]) => {
    nodes.forEach((node) => {
      if (node.children.length) {
        walk(node.children, [...parents, node])
      } else if (!map.has(node.key)) {
        map.set(node.key, createPage(node, parents))
      }
    })
  }
  walk(roots.value, [])
  pinned.value
    .filter((node) => !map.has(node.key))
    .forEach((node) => map.set(node.key, createPage(node, [])))
  return map
})

const createAction = (key: string, title: string, icon: string, run: () => unknown) => ({
  key,
  title,
  icon,
  initials: getPinyinInitials(title),
  run
})

const actions = computed((): PaletteItem[] => [
  createAction('profile', t('common.profile'), 'lucide:user-round', () =>
    router.push('/user/profile')
  ),
  createAction('message', t('layout.message'), 'lucide:bell', () =>
    router.push({ name: 'MyNotifyMessage' })
  ),
  createAction(
    'theme',
    t(appStore.getIsDark ? 'layout.useLight' : 'layout.useDark'),
    appStore.getIsDark ? 'lucide:sun' : 'lucide:moon',
    () => appStore.setIsDark(!appStore.getIsDark)
  ),
  ...(hideSetting
    ? []
    : [
        createAction(
          'setting',
          t('setting.projectSetting'),
          'lucide:sliders-horizontal',
          openSetting
        )
      ]),
  createAction('lock', t('lock.lockScreen'), 'lucide:lock', openLockDialog),
  createAction('logout', t('common.loginOut'), 'lucide:log-out', logout)
])

/** 匹配程度，数字越小越靠前；不匹配返回 -1 */
function getScore(item: PaletteItem, word: string): number {
  const title = item.title.toLowerCase()
  const checks = [
    title.startsWith(word),
    title.includes(word),
    item.initials.startsWith(word),
    item.initials.includes(word),
    !!item.hint?.toLowerCase().includes(word),
    !!item.path?.toLowerCase().includes(word)
  ]
  return checks.indexOf(true)
}

function search(items: PaletteItem[], word: string) {
  return items
    .map((item) => ({ item, score: getScore(item, word) }))
    .filter(({ score }) => score >= 0)
    .sort((a, b) => a.score - b.score)
    .map(({ item }) => item)
}

// 最近访问：按时间倒序保存页面路径，离开的菜单权限不影响保存，只显示仍存在的页面
const recentKeys = useLocalStorage<string[]>('recentPages', [])
watch(activeKey, (key) => {
  if (pages.value.has(key)) {
    recentKeys.value = [key, ...recentKeys.value.filter((item) => item !== key)].slice(
      0,
      MAX_RECENT + 1
    )
  }
})

const sections = computed(() => {
  const word = keyword.value.trim().toLowerCase()
  if (!word) {
    const recent = recentKeys.value
      .filter((key) => key !== activeKey.value)
      .map((key) => pages.value.get(key))
      .filter((item): item is PaletteItem => !!item)
      .slice(0, MAX_RECENT)
    return [
      { title: t('palette.recent'), items: recent },
      { title: t('palette.action'), items: actions.value }
    ].filter((section) => section.items.length)
  }
  return [
    {
      title: t('palette.page'),
      items: search([...pages.value.values()], word).slice(0, MAX_RESULT)
    },
    { title: t('palette.action'), items: search(actions.value, word) }
  ].filter((section) => section.items.length)
})

const flatItems = computed(() => sections.value.flatMap((section) => section.items))
const activeItem = computed(() => flatItems.value[activeIndex.value])

watch(keyword, () => (activeIndex.value = 0))

async function moveActive(step: number) {
  const count = flatItems.value.length
  if (!count) {
    return
  }
  activeIndex.value = (activeIndex.value + step + count) % count
  await nextTick()
  listRef.value?.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: 'nearest' })
}

function runItem(item?: PaletteItem, newTab = false) {
  if (!item) {
    return
  }
  visible.value = false
  newTab && item.runInNewTab ? item.runInNewTab() : item.run()
}

function handleKeydown(event: KeyboardEvent) {
  // 输入法组合输入时，回车、方向键交给输入法
  if (event.isComposing || event.keyCode === 229) {
    return
  }
  if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
    event.preventDefault()
    moveActive(event.key === 'ArrowDown' ? 1 : -1)
  } else if (event.key === 'Enter') {
    event.preventDefault()
    runItem(activeItem.value, event.metaKey || event.ctrlKey)
  }
}

useEventListener(window, 'keydown', (event: KeyboardEvent) => {
  if ((event.ctrlKey || event.metaKey) && !event.shiftKey && event.key?.toLowerCase() === 'k') {
    event.preventDefault()
    visible.value = !visible.value
  }
})
</script>

<template>
  <ElDialog
    v-model="visible"
    :aria-label="t('nav.search')"
    :show-close="false"
    append-to-body
    class="v-command-palette"
    top="12vh"
    width="min(600px, calc(100vw - 24px))"
    @closed="keyword = ''"
    @opened="inputRef?.focus()"
  >
    <div class="v-command-palette__input">
      <Icon :size="18" icon="lucide:search" />
      <input
        ref="inputRef"
        v-model="keyword"
        :aria-label="t('palette.placeholder')"
        :placeholder="t('palette.placeholder')"
        aria-controls="command-palette-list"
        autocomplete="off"
        role="combobox"
        spellcheck="false"
        @keydown="handleKeydown"
      />
      <kbd>{{ shortcut }}</kbd>
    </div>
    <div
      id="command-palette-list"
      ref="listRef"
      :aria-label="t('nav.search')"
      class="v-command-palette__list"
      role="listbox"
    >
      <template v-for="section in sections" :key="section.title">
        <p>{{ section.title }}</p>
        <button
          v-for="item in section.items"
          :key="item.key"
          :aria-selected="item === activeItem"
          :class="{ 'is-active': item === activeItem }"
          role="option"
          tabindex="-1"
          type="button"
          @click="runItem(item, $event.metaKey || $event.ctrlKey)"
          @mousemove="activeIndex = flatItems.indexOf(item)"
        >
          <Icon :icon="item.icon" :size="16" />
          <span class="v-command-palette__title">{{ item.title }}</span>
          <span v-if="item.hint" class="v-command-palette__hint">{{ item.hint }}</span>
        </button>
      </template>
      <div v-if="!flatItems.length" class="v-command-palette__empty">
        {{ t('palette.empty', { keyword }) }}
      </div>
    </div>
    <div class="v-command-palette__footer">
      <span><kbd>↑</kbd><kbd>↓</kbd>{{ t('palette.move') }}</span>
      <span><kbd>↵</kbd>{{ t('palette.open') }}</span>
      <span>{{ t('palette.tip') }}</span>
    </div>
  </ElDialog>
</template>

<style lang="scss">
// 弹窗挂在 body 下，这里不能用 scoped
.#{$elNamespace}-dialog.v-command-palette {
  padding: 0;
  overflow: hidden;

  .#{$elNamespace}-dialog__header {
    display: none;
  }

  .#{$elNamespace}-dialog__body {
    padding: 0;
  }
}

.v-command-palette {
  kbd {
    display: inline-block;
    min-width: 18px;
    padding: 0 5px;
    font-family: inherit;
    font-size: 11px;
    line-height: 18px;
    color: var(--el-text-color-secondary);
    text-align: center;
    border: 1px solid var(--el-border-color-light);
    border-radius: 5px;
    box-sizing: border-box;
  }

  &__input {
    display: flex;
    height: 52px;
    padding: 0 14px 0 16px;
    color: var(--el-text-color-secondary);
    border-bottom: 1px solid var(--el-border-color-lighter);
    align-items: center;
    gap: 12px;

    input {
      height: 100%;
      min-width: 0;
      padding: 0;
      font: inherit;
      font-size: 16px;
      color: var(--el-text-color-primary);
      background: transparent;
      border: 0;
      outline: none;
      flex: 1;

      &::placeholder {
        color: var(--el-text-color-placeholder);
      }
    }
  }

  &__list {
    max-height: min(420px, 56vh);
    min-height: 120px;
    padding: 6px;
    overflow-y: auto;

    p {
      padding: 8px 10px 4px;
      margin: 0;
      font-size: 12px;
      color: var(--el-text-color-secondary);
    }

    button {
      display: flex;
      width: 100%;
      height: 38px;
      padding: 0 10px;
      font: inherit;
      font-size: 14px;
      color: var(--el-text-color-primary);
      text-align: left;
      cursor: pointer;
      background: transparent;
      border: 0;
      border-radius: var(--app-radius);
      align-items: center;
      gap: 12px;

      &.is-active {
        background: var(--el-fill-color-light);
      }
    }
  }

  &__title {
    flex: none;
  }

  &__hint {
    overflow: hidden;
    font-size: 12px;
    color: var(--el-text-color-secondary);
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &__empty {
    padding: 44px 16px;
    font-size: 14px;
    color: var(--el-text-color-secondary);
    text-align: center;
  }

  &__footer {
    display: flex;
    padding: 9px 16px;
    font-size: 12px;
    color: var(--el-text-color-secondary);
    background: var(--el-fill-color-extra-light);
    border-top: 1px solid var(--el-border-color-lighter);
    gap: 18px;

    span {
      display: inline-flex;
      align-items: center;
      gap: 4px;
    }

    span:last-child {
      margin-left: auto;
    }
  }
}

@media (width < 768px) {
  .v-command-palette__footer {
    display: none;
  }
}
</style>
