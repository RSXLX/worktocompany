<!-- 锁定后的全屏页面：时间、日期与解锁 -->
<script lang="ts" setup>
import { useNow } from '@/hooks/web/useNow'
import { useLockStore } from '@/store/modules/lock'
import { useUserStore } from '@/store/modules/user'

defineOptions({ name: 'LockPage' })

const { t } = useI18n()
const { replace } = useRouter()
const userStore = useUserStore()
const lockStore = useLockStore()
const { hour, minute, month, day, week } = useNow(true)

const password = ref('')
const hasError = ref(false)

/** 解锁 */
function unLock() {
  if (!password.value) {
    return
  }
  hasError.value = !lockStore.unLock(password.value)
  if (hasError.value) {
    password.value = ''
  }
}

/** 返回登录 */
async function goLogin() {
  // 登出时统一清理 token、用户缓存、标签页与本会话的动态路由（接口失败时同样清理）
  await userStore.loginOut().catch(() => {})
  lockStore.resetLockInfo()
  replace('/login')
}

/** 回车解锁；输入法组合输入（确认候选词）与按住重复触发时忽略 */
function handleEnter(e: KeyboardEvent) {
  if (e.isComposing || e.keyCode === 229 || e.repeat) {
    return
  }
  unLock()
}
</script>

<template>
  <div class="v-lock-page">
    <div class="v-lock-page__clock">
      <time>{{ hour }}:{{ minute }}</time>
      <p>{{ month }}月{{ day }}日 {{ week }}</p>
    </div>
    <div class="v-lock-page__form">
      <UserAvatar :name="userStore.getUser.nickname" :size="56" :src="userStore.getUser.avatar" />
      <strong>{{ userStore.getUser.nickname }}</strong>
      <ElInput
        v-model="password"
        :aria-label="t('lock.placeholder')"
        :placeholder="t('lock.placeholder')"
        autocomplete="off"
        autofocus
        size="large"
        type="password"
        @input="hasError = false"
        @keydown.enter="handleEnter"
      >
        <template #suffix>
          <button :aria-label="t('lock.entrySystem')" type="button" @click="unLock">
            <Icon icon="lucide:arrow-right" />
          </button>
        </template>
      </ElInput>
      <p :class="{ 'is-visible': hasError }" role="alert">{{
        hasError ? t('lock.message') : ''
      }}</p>
      <ElButton link @click="goLogin">{{ t('lock.backToLogin') }}</ElButton>
    </div>
  </div>
</template>

<style lang="scss" scoped>
.v-lock-page {
  position: fixed;
  inset: 0;
  z-index: 5000;
  display: flex;
  color: var(--el-text-color-primary);
  background: var(--app-canvas-color);
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 56px;

  &__clock {
    text-align: center;

    time {
      font-size: clamp(72px, 16vw, 148px);
      font-weight: 300;
      font-variant-numeric: tabular-nums;
      line-height: 1;
      letter-spacing: -0.04em;
    }

    p {
      margin: 12px 0 0;
      font-size: 16px;
      color: var(--el-text-color-secondary);
    }
  }

  &__form {
    display: flex;
    width: 260px;
    flex-direction: column;
    align-items: center;
    gap: 10px;

    .#{$elNamespace}-input {
      margin-top: 8px;
    }

    :deep(.#{$elNamespace}-input__suffix) button {
      display: grid;
      width: 28px;
      height: 28px;
      padding: 0;
      margin-right: -6px;
      color: var(--app-on-primary);
      cursor: pointer;
      background: var(--el-color-primary);
      border: 0;
      border-radius: 50%;
      place-items: center;
    }

    p {
      height: 18px;
      margin: 0;
      font-size: 13px;
      line-height: 18px;
      color: var(--el-color-danger);
    }
  }
}
</style>
