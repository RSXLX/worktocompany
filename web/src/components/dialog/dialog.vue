<script lang="ts" setup>
import { isNumber } from '@/utils'

// 关闭自动透传：attrs 只经模板中的 getBindValue() 转发一次，避免透传在显式 align-center 之后再次合并原始值
defineOptions({ name: 'Dialog', inheritAttrs: false })

const { t } = useI18n()
const slots = useSlots()
const emits = defineEmits<{
  'update:modelValue': [value: boolean]
}>()

const props = withDefaults(
  defineProps<{
    modelValue?: boolean
    title?: string
    fullscreen?: boolean
    defaultFullscreen?: boolean
    width?: string | number // 不设默认值，由 ElDialog 取 Element Plus 默认 50%
    scroll?: boolean // 是否开启滚动条。如果是的话，按照 maxHeight 设置最大高度
    maxHeight?: string | number
    loading?: boolean
    closeOnClickModal?: boolean // 点击遮罩是否关闭；声明为 prop 由 Vue 归一化写法，未传与 undefined 取 false
  }>(),
  {
    modelValue: false,
    title: 'Dialog',
    fullscreen: true,
    defaultFullscreen: false,
    scroll: false,
    maxHeight: '400px',
    loading: false,
    closeOnClickModal: false
  }
)

const attrs = useAttrs()

/**
 * 转发给 ElDialog 的 attrs + props，剔除本组件自用属性与 align-center 原始值（由 alignCenter 单独传）
 *
 * 渲染时调用而不用 computed：attrs 起初为空时整体展开不会建立依赖
 */
function getBindValue() {
  const delArr: string[] = [
    'fullscreen',
    'defaultFullscreen',
    'title',
    'maxHeight',
    'loading',
    'closeOnClickModal',
    'alignCenter',
    'align-center'
  ]
  const obj = { ...attrs, ...props }
  for (const key in obj) {
    if (delArr.indexOf(key) !== -1) {
      delete obj[key]
    }
  }
  return obj
}

const alignCenter = computed(() => {
  // 调用方传了 align-center（含 false）时照用，值为 undefined 视为未传
  const explicit = attrs.alignCenter !== undefined ? attrs.alignCenter : attrs['align-center']
  if (explicit !== undefined) {
    return explicit as boolean
  }
  // 传了 top 时交回 ElDialog 默认
  return attrs.top !== undefined ? undefined : true
}) // 默认用 ElDialog 自带 align-center 垂直居中，不改全局遮罩样式

const isFullscreen = ref(props.defaultFullscreen)

watch(
  () => props.modelValue,
  (visible) => {
    if (visible) {
      isFullscreen.value = props.defaultFullscreen
    }
  }
)

/** 切换全屏 */
function toggleFull() {
  isFullscreen.value = !unref(isFullscreen)
}

const dialogHeight = ref(isNumber(props.maxHeight) ? `${props.maxHeight}px` : props.maxHeight)

watch(
  () => isFullscreen.value,
  async (val: boolean) => {
    await nextTick()
    if (val) {
      const windowHeight = document.documentElement.offsetHeight
      // 全屏时内容区高度：去掉标题栏、内容上下留白与底部操作栏
      dialogHeight.value = `${windowHeight - 56 - 32 - (slots.footer ? 61 : 0)}px`
    } else {
      dialogHeight.value = isNumber(props.maxHeight) ? `${props.maxHeight}px` : props.maxHeight
    }
  },
  {
    immediate: true
  }
)

/** maxHeight 变化时同步高度；全屏时保持全屏高度，退出全屏时由上方 watch 取最新 maxHeight */
watch(
  () => props.maxHeight,
  (val) => {
    if (unref(isFullscreen)) {
      return
    }
    dialogHeight.value = isNumber(val) ? `${val}px` : val
  }
)

const dialogStyle = computed(() => ({ height: unref(dialogHeight) }))

const closing = ref(false) // 关闭动画进行中，期间屏蔽底部按钮点击

/** 关闭弹窗 */
function closeHandler() {
  emits('update:modelValue', false)
  closing.value = true
}

/** 关闭动画结束 */
function closedHandler() {
  closing.value = false
}
</script>

<template>
  <!-- 顺序即合并优先级：v-bind 之前是可被调用方 attrs 覆盖的默认值，之后是组件自身决定的值 -->
  <ElDialog
    destroy-on-close
    lock-scroll
    draggable
    :show-close="false"
    v-bind="getBindValue()"
    :align-center="alignCenter"
    :close-on-click-modal="closeOnClickModal"
    :fullscreen="isFullscreen"
    :width="width"
    class="com-dialog"
    @close="closeHandler"
    @closed="closedHandler"
  >
    <template #header="{ close, titleId, titleClass }">
      <div class="com-dialog__header">
        <div :id="titleId" :class="['com-dialog__title', titleClass]">
          <slot name="title">{{ title }}</slot>
        </div>
        <button
          v-if="fullscreen"
          :aria-label="t(isFullscreen ? 'layout.exitFullscreen' : 'layout.enterFullscreen')"
          :aria-pressed="isFullscreen"
          class="com-dialog__tool lt-md:hidden"
          type="button"
          @click="toggleFull"
        >
          <Icon :icon="isFullscreen ? 'lucide:minimize-2' : 'lucide:maximize-2'" :size="14" />
        </button>
        <button
          :aria-label="t('common.close')"
          class="com-dialog__tool"
          type="button"
          @click.stop="close"
        >
          <Icon icon="lucide:x" :size="16" />
        </button>
      </div>
    </template>

    <div v-loading="loading" :style="loading ? { minHeight: '120px' } : undefined">
      <template v-if="!loading">
        <ElScrollbar v-if="scroll" :style="dialogStyle">
          <slot></slot>
        </ElScrollbar>
        <slot v-else></slot>
      </template>
    </div>
    <template v-if="slots.footer" #footer>
      <div :style="{ pointerEvents: closing ? 'none' : 'auto' }" class="com-dialog__footer">
        <slot name="footer"></slot>
      </div>
    </template>
  </ElDialog>
</template>

<style lang="scss">
// class 直接落在 .el-dialog 上：标题栏、内容、底部操作栏各自留白，分隔线通栏
.#{$elNamespace}-dialog.com-dialog {
  max-width: calc(100vw - 24px);
  padding: 0;

  > .#{$elNamespace}-dialog__header {
    padding: 0;
    margin: 0;
  }

  > .#{$elNamespace}-dialog__body {
    padding: 16px 20px;
    color: var(--el-text-color-primary);
  }

  > .#{$elNamespace}-dialog__footer {
    padding: 14px 20px;
    border-top: 1px solid var(--el-border-color-lighter);
  }
}

.com-dialog {
  &__header {
    display: flex;
    gap: 4px;
    align-items: center;
    height: 56px;
    padding: 0 14px 0 20px;
    border-bottom: 1px solid var(--el-border-color-lighter);
  }

  &__title {
    min-width: 0;
    margin-right: auto;
    overflow: hidden;
    font-size: 16px;
    font-weight: 600;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &__tool {
    display: inline-flex;
    width: 28px;
    height: 28px;
    padding: 0;
    color: var(--el-text-color-secondary);
    cursor: pointer;
    background: transparent;
    border: 0;
    border-radius: 7px;
    flex: none;
    align-items: center;
    justify-content: center;

    &:hover {
      color: var(--el-text-color-primary);
      background-color: var(--el-fill-color);
    }
  }

  // 主操作固定在最右：页面里「确定」写在前或在后都一样
  &__footer {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    justify-content: flex-end;

    .#{$elNamespace}-button + .#{$elNamespace}-button {
      margin-left: 0;
    }

    > .#{$elNamespace}-button--primary {
      order: 1;
    }
  }
}
</style>
