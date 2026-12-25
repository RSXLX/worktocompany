<script lang="ts" setup>
import { useDesign } from '@/hooks/web/useDesign'

defineOptions({ name: 'ContentWrap' })

const { getPrefixCls } = useDesign()

const prefixCls = getPrefixCls('content-wrap')

// 内容块：筛选栏、表格、普通内容的外观由 src/styles/page.scss 按内部结构决定
withDefaults(
  defineProps<{
    title?: string
    message?: string
    bodyStyle?: Record<string, any>
  }>(),
  {
    title: '',
    message: '',
    bodyStyle: undefined
  }
)
</script>

<template>
  <ElCard :body-style="bodyStyle" :class="prefixCls" shadow="never">
    <template v-if="title || $slots.header" #header>
      <div class="flex items-center gap-8px">
        <span v-if="title">{{ title }}</span>
        <ElTooltip v-if="message" placement="right">
          <template #content>
            <div class="max-w-240px">{{ message }}</div>
          </template>
          <Icon
            :size="14"
            class="text-[var(--el-text-color-placeholder)]"
            icon="lucide:circle-question-mark"
          />
        </ElTooltip>
        <div class="min-w-0 flex flex-1 items-center">
          <slot name="header"></slot>
        </div>
      </div>
    </template>
    <slot></slot>
  </ElCard>
</template>
