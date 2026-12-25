<!-- 流程图标：上传过图片时显示图片，否则按流程标识与名称显示图标 -->
<script lang="ts" setup>
import { getProcessLook } from './look'

defineOptions({ name: 'ProcessIcon' })

const props = withDefaults(
  defineProps<{ name?: string; processKey?: string; src?: string; size?: number }>(),
  { name: '', processKey: '', src: '', size: 36 }
)

const look = computed(() => getProcessLook(props.name, props.processKey))
</script>

<template>
  <ElImage
    v-if="src"
    :src="src"
    :style="{ width: `${size}px`, height: `${size}px`, borderRadius: `${size * 0.29}px` }"
    class="flex-none"
    fit="cover"
  />
  <IconTile v-else :icon="look.icon" :size="size" :tone="look.tone" />
</template>
