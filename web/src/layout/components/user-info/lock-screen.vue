<!-- 锁屏：设置密码的弹窗与锁定后的全屏页面，挂在布局根节点，刷新后仍保持锁定 -->
<script lang="ts" setup>
import { useLockScreen } from '@/hooks/web/useLockScreen'
import { useLockStore } from '@/store/modules/lock'

import LockDialog from './components/lock-dialog.vue'
import LockPage from './components/lock-page.vue'

defineOptions({ name: 'LockScreen' })

const { lockDialogVisible } = useLockScreen()
const lockStore = useLockStore()
const isLocked = computed(() => lockStore.getLockInfo?.isLock ?? false)
</script>

<template>
  <LockDialog v-if="lockDialogVisible" v-model="lockDialogVisible" />
  <Teleport to="body">
    <Transition name="v-lock">
      <LockPage v-if="isLocked" />
    </Transition>
  </Teleport>
</template>

<style lang="scss">
.v-lock-enter-active,
.v-lock-leave-active {
  transition: opacity 0.24s;
}

.v-lock-enter-from,
.v-lock-leave-to {
  opacity: 0;
}
</style>
