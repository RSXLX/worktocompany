<script lang="ts" setup>
import { useAppStore } from '@/store/modules/app'

defineOptions({ name: 'Footer' })

const appStore = useAppStore()
const year = new Date().getFullYear()
</script>

<template>
  <footer class="v-footer">© {{ year }} {{ appStore.getTitle }}</footer>
</template>

<style lang="scss" scoped>
.v-footer {
  height: var(--app-footer-height);
  font-size: 12px;
  line-height: var(--app-footer-height);
  color: var(--el-text-color-secondary);
  text-align: center;
}
</style>
