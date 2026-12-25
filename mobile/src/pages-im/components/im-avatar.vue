<script lang="ts" setup>
/** 会话头像：样式与全局 yd-avatar 一致，这里只保留 IM 页面原有的 rpx 字符串尺寸 */
withDefaults(defineProps<{
  name?: string
  round?: boolean // 历史参数，头像统一为圆角方形
  size?: string
  src?: string
}>(), {
  name: '',
  round: true,
  size: '80rpx',
  src: '',
})
</script>

<template>
  <yd-avatar :name="name" :src="src" :size="Number.parseInt(size)" />
</template>
