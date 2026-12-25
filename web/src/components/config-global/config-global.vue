<script setup lang="ts">
import type { PropType } from 'vue'

import { provide, computed, watchEffect } from 'vue'

import { ComponentSize, ElConfigProvider } from 'element-plus'
import { useWindowSize } from '@vueuse/core'

import { useLocaleStore } from '@/store/modules/locale'
import { useAppStore } from '@/store/modules/app'
import { useDesign } from '@/hooks/web/useDesign'

const { variables } = useDesign()

const appStore = useAppStore()

// 原生运行时 props 声明，保留尺寸取值的运行时校验与默认 default；props 仍 provide 给 configGlobal 使用方
const props = defineProps({
  size: {
    type: String as PropType<ComponentSize>,
    default: 'default',
    validator: (v: string) => ['default', 'small', 'large'].includes(v)
  }
})

provide('configGlobal', props)

const { width } = useWindowSize()

// 手机宽度，与 var.css 的 768 断点一致
watchEffect(() => appStore.setMobile(width.value < 768))

// 多语言相关
const localeStore = useLocaleStore()

const currentLocale = computed(() => localeStore.currentLocale)
</script>

<template>
  <ElConfigProvider
    :namespace="variables.elNamespace"
    :locale="currentLocale.elLocale"
    :message="{ max: 5 }"
    :size="size"
  >
    <slot></slot>
  </ElConfigProvider>
</template>
