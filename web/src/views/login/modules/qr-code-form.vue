<!-- 扫码登录：显示二维码并轮询，手机端确认后进入系统 -->
<script lang="ts" setup>
import type { AuthQrcodeCreateRespVO } from '@/api/login'

import { createQrcode as createQrcodeApi, pollQrcode } from '@/api/login'
import { deleteUserCache } from '@/hooks/web/useCache'
import { setToken } from '@/utils/auth'
import { AuthQrcodeStatusEnum } from '@/utils/constants'

import { LoginFormTitle } from '../components'
import { LoginStateEnum, resolveLoginRedirect, useLoginState } from '../use-login'

defineOptions({ name: 'QrCodeForm' })

const POLL_INTERVAL = 2000 // 查询扫码状态的间隔，单位：毫秒

const { t } = useI18n()
const { getLoginState } = useLoginState()
const visible = computed(() => getLoginState.value === LoginStateEnum.QR_CODE)
const route = useRoute()
const router = useRouter()

const qrcode = ref<AuthQrcodeCreateRespVO>()
const loading = ref(false)
const error = ref('')
let stopPolling = () => {}

/** 生成扫码登录二维码并轮询扫码状态 */
async function createQrcode() {
  stopPolling()
  let stopped = false
  let pollTimer: ReturnType<typeof setTimeout> | undefined
  stopPolling = () => {
    stopped = true
    clearTimeout(pollTimer)
  }
  const fail = () => {
    if (stopped) {
      return
    }
    stopPolling()
    loading.value = false
    error.value = t(qrcode.value ? 'login.qrExpired' : 'login.qrFailed')
  }
  qrcode.value = undefined
  error.value = ''
  loading.value = true
  try {
    const ticket = await createQrcodeApi()
    if (stopped) {
      return
    }
    qrcode.value = ticket
    loading.value = false

    const poll = async () => {
      try {
        const result = await pollQrcode({ qrcodeId: ticket.qrcodeId, secret: ticket.secret })
        if (stopped) {
          return
        }
        if (result.status === AuthQrcodeStatusEnum.WAITING) {
          pollTimer = setTimeout(poll, POLL_INTERVAL)
          return
        }
        if (result.status !== AuthQrcodeStatusEnum.CONFIRMED || !result.login) {
          fail()
          return
        }
        stopPolling()
        deleteUserCache()
        setToken(result.login)
        // 整页跳转，清除内存中的用户、权限及动态路由；目标只接受站内路径
        location.assign(router.resolve(resolveLoginRedirect(route.query.redirect)).href)
      } catch {
        fail()
      }
    }
    pollTimer = setTimeout(poll, POLL_INTERVAL)
  } catch {
    fail()
  }
}

watch(
  visible,
  (value) => {
    stopPolling()
    if (value) {
      createQrcode()
    }
  },
  { immediate: true }
)

/** 卸载 */
onBeforeUnmount(() => stopPolling())
</script>

<template>
  <section v-show="visible" class="login-form">
    <LoginFormTitle :description="t('login.qrDesc')" :title="t('login.qrTitle')" />
    <div v-loading="loading" class="qr-code">
      <!-- 二维码固定为白底黑码，深色主题下也能识别 -->
      <Qrcode
        v-if="qrcode"
        :class="{ 'is-expired': error }"
        :text="qrcode.qrContent"
        :width="208"
      />
      <div v-if="error" class="qr-code__mask">
        <p>{{ error }}</p>
        <ElButton type="primary" @click="createQrcode">
          <Icon icon="lucide:refresh-cw" />
          {{ t('login.qrRefresh') }}
        </ElButton>
      </div>
    </div>
  </section>
</template>

<style lang="scss" scoped>
.qr-code {
  position: relative;
  display: grid;
  width: 248px;
  height: 248px;
  overflow: hidden;
  background: #fff;
  border: 1px solid var(--el-border-color);
  border-radius: var(--app-radius-lg);
  place-items: center;

  .is-expired {
    opacity: 0.12;
  }

  &__mask {
    position: absolute;
    display: grid;
    padding: 24px;
    font-size: 14px;
    color: #1d1b18;
    text-align: center;
    background: rgb(255 255 255 / 72%);
    inset: 0;
    align-content: center;
    justify-items: center;
    gap: 14px;

    p {
      margin: 0;
    }
  }
}
</style>
