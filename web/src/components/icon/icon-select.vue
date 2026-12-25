<script lang="ts" setup>
import { onClickOutside } from '@vueuse/core'

import { loadIconCollection } from '@/plugins/svg-icon'

defineOptions({ name: 'IconSelect' })

const props = withDefaults(
  defineProps<{
    modelValue?: string // 完整图标名，如 lucide:house；也可手动输入 svg-icon:xxx 或历史名称 ep:edit
    clearable?: boolean // 可清空；开启时再次点击已选中的图标也视为清空
    placeholder?: string
    pageSize?: number // 每页图标数
  }>(),
  {
    modelValue: undefined,
    clearable: false,
    placeholder: '请选择图标',
    pageSize: 80
  }
)
const emit = defineEmits<{
  'update:modelValue': [value: string]
  change: [value: string]
}>()

const POPPER_CLASS = 'icon-select-popper' // 弹层挂在 body 下，点击外部关闭时按该类名排除弹层内部
const PREFIX = 'lucide'

const selectorRef = ref<HTMLElement>()
const visible = ref(false)
const icons = shallowRef<string[]>([]) // 可浏览的完整图标名
const loading = ref(false)
const failed = ref(false)
const keyword = ref('')
const currentPage = ref(1)

const inputValue = computed({
  get: () => props.modelValue,
  set: (value) => updateValue(value ?? '')
})
const filteredIcons = computed(() => {
  const value = keyword.value.trim().toLowerCase()
  return value ? icons.value.filter((icon) => icon.includes(value)) : icons.value
})
const pageIcons = computed(() => {
  const start = props.pageSize * (currentPage.value - 1)
  return filteredIcons.value.slice(start, start + props.pageSize)
})

/** 首次打开时加载图标集 */
async function loadIcons() {
  if (icons.value.length || loading.value) {
    return
  }
  loading.value = true
  failed.value = false
  try {
    const collection = await loadIconCollection(PREFIX)
    icons.value = Object.keys(collection?.icons ?? {}).map((name) => `${PREFIX}:${name}`)
  } catch {
    failed.value = true
  } finally {
    loading.value = false
  }
}

/** 更新绑定值，值变化时触发 change */
function updateValue(value: string) {
  const changed = value !== (props.modelValue ?? '')
  emit('update:modelValue', value)
  if (changed) {
    emit('change', value)
  }
}

/** 选择图标；开启 clearable 时，再次点击已选中的图标视为清空 */
function handleSelect(icon: string) {
  updateValue(props.clearable && icon === props.modelValue ? '' : icon)
  visible.value = false
}

/** 定位到选中图标所在页，不在当前结果中时回到第 1 页 */
function locateSelected() {
  const index = props.modelValue ? filteredIcons.value.indexOf(props.modelValue) : -1
  currentPage.value = index >= 0 ? Math.floor(index / props.pageSize) + 1 : 1
}

onClickOutside(selectorRef, () => (visible.value = false), { ignore: [`.${POPPER_CLASS}`] })

watch(visible, async (value) => {
  if (value) {
    await loadIcons()
    locateSelected()
  }
})
watch(keyword, locateSelected)
</script>

<template>
  <div ref="selectorRef" class="icon-select">
    <ElInput
      v-model="inputValue"
      :clearable="clearable"
      :placeholder="placeholder"
      @click="visible = !visible"
      @clear="visible = false"
    >
      <template #append>
        <ElPopover
          :persistent="false"
          :popper-class="POPPER_CLASS"
          :visible="visible"
          :width="356"
          placement="bottom-end"
        >
          <template #reference>
            <button
              type="button"
              class="icon-select__trigger"
              aria-label="选择图标"
              @click="visible = !visible"
            >
              <Icon :icon="modelValue || 'lucide:layout-grid'" />
            </button>
          </template>

          <ElInput v-model="keyword" clearable placeholder="按英文名搜索，如 calendar">
            <template #prefix><Icon icon="lucide:search" :size="14" /></template>
          </ElInput>
          <div v-loading="loading" class="icon-select__grid">
            <button
              v-for="icon in pageIcons"
              :key="icon"
              type="button"
              :title="icon"
              :class="['icon-select__item', { 'is-active': icon === modelValue }]"
              @click="handleSelect(icon)"
            >
              <Icon :icon="icon" :size="18" />
            </button>
            <p v-if="!loading && !pageIcons.length" class="icon-select__empty">
              {{ failed ? '图标加载失败，请重新打开' : '没有匹配的图标' }}
            </p>
          </div>
          <ElPagination
            v-model:current-page="currentPage"
            :page-size="pageSize"
            :total="filteredIcons.length"
            :pager-count="5"
            background
            hide-on-single-page
            layout="prev, pager, next"
            size="small"
            class="justify-center"
          />
        </ElPopover>
      </template>
    </ElInput>
  </div>
</template>

<style lang="scss" scoped>
.icon-select {
  width: 100%;

  :deep(.el-input-group__append) {
    padding: 0;
  }

  &__trigger {
    display: flex;
    width: 34px;
    height: 100%;
    padding: 0;
    color: var(--el-text-color-regular);
    cursor: pointer;
    background: transparent;
    border: 0;
    align-items: center;
    justify-content: center;
  }

  &__grid {
    display: grid;
    min-height: 272px;
    margin: 10px 0;
    grid-template-columns: repeat(10, 1fr);
    align-content: start;
    gap: 2px;
  }

  &__item {
    display: flex;
    height: 32px;
    padding: 0;
    color: var(--el-text-color-regular);
    cursor: pointer;
    background: transparent;
    border: 0;
    border-radius: var(--app-radius-sm);
    align-items: center;
    justify-content: center;

    &:hover {
      color: var(--el-text-color-primary);
      background-color: var(--el-fill-color);
    }

    &.is-active {
      color: var(--app-on-primary);
      background-color: var(--el-color-primary);
    }
  }

  &__empty {
    padding: 80px 0;
    margin: 0;
    font-size: 13px;
    color: var(--el-text-color-secondary);
    text-align: center;
    grid-column: 1 / -1;
  }
}
</style>
