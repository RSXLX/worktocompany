<!-- 设置锁屏密码 -->
<script lang="ts" setup>
import type { FormInstance, InputInstance } from 'element-plus'

import { useValidator } from '@/hooks/web/useValidator'
import { useLockStore } from '@/store/modules/lock'
import { useUserStore } from '@/store/modules/user'

defineOptions({ name: 'LockDialog' })

const dialogVisible = defineModel<boolean>({ default: false })

const { t } = useI18n()
const { required } = useValidator()
const lockStore = useLockStore()
const userStore = useUserStore()

const formData = ref({ password: '' })
const formRules = reactive({ password: [required()] })
const formRef = ref<FormInstance>()
const passwordRef = ref<InputInstance>()
const locking = ref(false) // 校验处理中，避免连续回车重复执行

/** 校验密码后锁定屏幕 */
async function handleLock() {
  if (locking.value) {
    return
  }
  locking.value = true
  try {
    const valid = await formRef.value?.validate(() => undefined)
    if (!valid) {
      return
    }
    lockStore.lock(formData.value.password)
    dialogVisible.value = false
  } finally {
    locking.value = false
  }
}

/** 回车锁定；输入法组合输入（确认候选词）与按住重复触发时忽略 */
function handleEnter(e: KeyboardEvent) {
  if (e.isComposing || e.keyCode === 229 || e.repeat) {
    return
  }
  return handleLock()
}

/** 弹窗打开动画结束后聚焦密码框（首次挂载与重新打开都会触发） */
function handleOpened() {
  passwordRef.value?.focus()
}
</script>

<template>
  <Dialog
    v-model="dialogVisible"
    :fullscreen="false"
    :title="t('lock.lockScreen')"
    width="400px"
    @opened="handleOpened"
  >
    <div class="mb-18px flex items-center gap-12px">
      <UserAvatar :name="userStore.getUser.nickname" :size="40" :src="userStore.getUser.avatar" />
      <div>
        <div class="font-500">{{ userStore.getUser.nickname }}</div>
        <div class="text-13px text-[var(--el-text-color-secondary)]">{{ t('lock.tip') }}</div>
      </div>
    </div>
    <!-- 阻止原生 submit 默认动作，避免单输入框回车整页刷新 -->
    <ElForm ref="formRef" :model="formData" :rules="formRules" label-position="top" @submit.prevent>
      <ElFormItem :label="t('lock.lockPassword')" class="!mb-4px" prop="password">
        <ElInput
          ref="passwordRef"
          v-model="formData.password"
          :placeholder="t('lock.placeholder')"
          autocomplete="off"
          show-password
          type="password"
          @keydown.enter="handleEnter"
        />
      </ElFormItem>
    </ElForm>
    <template #footer>
      <ElButton type="primary" @click="handleLock">{{ t('lock.lock') }}</ElButton>
      <ElButton @click="dialogVisible = false">{{ t('common.cancel') }}</ElButton>
    </template>
  </Dialog>
</template>
