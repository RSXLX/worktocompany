<!-- 卡片标题，用在 ElCard 的 header 插槽；ContentWrap 直接传 title 即可 -->
<script lang="ts" setup>
defineOptions({ name: 'CardTitle' })

defineProps<{
  title: string
}>()
</script>

<template>
  <span class="text-15px font-600 text-[var(--el-text-color-primary)]">{{ title }}</span>
</template>
