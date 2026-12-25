<!-- 账号登录；带 social 时，登录的同时绑定该第三方账号 -->
<script lang="ts" setup>
import type { LoginSocialCallback } from '../use-login'
import type { FormInstance } from 'element-plus'

import { login, socialAuthRedirect } from '@/api/login'
import { Verify } from '@/components/captcha'
import { useValidator } from '@/hooks/web/useValidator'
import * as authUtil from '@/utils/auth'
import { SystemUserSocialTypeEnum } from '@/utils/constants'
import { buildSocialRedirectUri } from '@/utils/social'

import { LoginFormTitle, LoginTenant } from '../components'
import {
  getCaptchaSize,
  LoginStateEnum,
  resolveLoginRedirect,
  useEnterSystem,
  useLoginState,
  useLoginTenant
} from '../use-login'

defineOptions({ name: 'LoginForm' })

const props = defineProps<{
  social?: LoginSocialCallback
  redirect?: string // 登录后前往的地址，缺省取当前路由的 redirect
}>()

const { t } = useI18n()
const { required } = useValidator()
const { tenantList, loadTenantList, validateTenant } = useLoginTenant()
const { setLoginState, getLoginState } = useLoginState()
const { currentRoute, resolve } = useRouter()
const enterSystem = useEnterSystem()

const captchaEnable = import.meta.env.VITE_APP_CAPTCHA_ENABLE !== 'false'
const captchaType = 'blockPuzzle' // blockPuzzle 滑块 clickWord 点击文字 pictureWord 文字验证码
const captchaSize = getCaptchaSize()

/** 已配置的第三方登录，见 .env 的 VITE_APP_SOCIAL_LOGIN_TYPES */
const socialList = Object.values(SystemUserSocialTypeEnum).filter((item) =>
  (import.meta.env.VITE_APP_SOCIAL_LOGIN_TYPES ?? '').split(',').includes(String(item.type))
)

const formRef = ref<FormInstance>()
const verifyRef = ref<InstanceType<typeof Verify>>()
const loading = ref(false)
const visible = computed(() => getLoginState.value === LoginStateEnum.LOGIN)
const target = computed(() => props.redirect ?? currentRoute.value.query.redirect)

const rules = {
  tenantId: [required()],
  username: [required()],
  password: [required()]
}
const formData = reactive({
  tenantId: undefined as number | undefined,
  username: import.meta.env.VITE_APP_DEFAULT_LOGIN_USERNAME || '',
  password: import.meta.env.VITE_APP_DEFAULT_LOGIN_PASSWORD || '',
  rememberMe: true
})

// 登录进行中的同步锁：Enter 与点击、验证码 success 重复回调只触发一次登录
let pending = false

/** 点击登录：开启验证码时先弹出验证码，通过后再登录 */
async function handleSubmit() {
  if (pending) {
    return
  }
  // 先校验表单，避免完成验证码后才提示漏填
  const valid = await formRef.value?.validate(() => undefined)
  if (!valid) {
    return
  }
  if (captchaEnable) {
    verifyRef.value?.show()
  } else {
    await handleLogin()
  }
}

/** 登录 */
async function handleLogin({ captchaVerification = '' } = {}) {
  if (pending) {
    return
  }
  pending = true
  loading.value = true
  try {
    if (!(await validateTenant(formRef.value, formData.tenantId))) {
      return
    }
    const token = await login({
      username: formData.username,
      password: formData.password,
      captchaVerification,
      ...(props.social && {
        socialType: props.social.type,
        socialCode: props.social.code,
        socialState: props.social.state
      })
    })
    if (!token) {
      return
    }
    if (formData.rememberMe) {
      authUtil.setLoginForm({
        username: formData.username,
        rememberMe: true,
        tenantName: tenantList.value.find((item) => item.id === formData.tenantId)?.name ?? ''
      })
    } else {
      authUtil.removeLoginForm()
    }
    await enterSystem(token, target.value)
  } finally {
    pending = false
    loading.value = false
  }
}

/** 扫码登录与账号登录一样，先确定公司 */
async function handleQrCode() {
  if (await validateTenant(formRef.value, formData.tenantId)) {
    setLoginState(LoginStateEnum.QR_CODE)
  }
}

/** 第三方登录：跳转到授权页，回调页沿用此处选中的公司 */
async function handleSocial(type: number) {
  if (!(await validateTenant(formRef.value, formData.tenantId))) {
    return
  }
  // type、redirect 需要先 encode 一次，否则钉钉回调会丢失；回调页 social-login.vue 会先 decode 再取值
  const redirectUri = buildSocialRedirectUri(resolve('/social-login').href, {
    type,
    redirect: resolveLoginRedirect(target.value)
  })
  window.location.href = await socialAuthRedirect(type, encodeURIComponent(redirectUri))
}

watch(
  () => formData.rememberMe,
  (rememberMe) => {
    if (!rememberMe) {
      authUtil.removeLoginForm()
    }
  }
)

/** 填入记住的账号，并选中默认公司 */
onMounted(async () => {
  const cache = authUtil.getLoginForm()
  if (cache) {
    formData.username = cache.username || formData.username
    formData.rememberMe = cache.rememberMe
  }
  // 绑定第三方账号时，优先选中发起授权时的公司
  formData.tenantId = await loadTenantList(
    cache?.tenantName,
    props.social ? authUtil.getTenantId() : undefined
  )
})
</script>

<template>
  <ElForm
    v-show="visible"
    ref="formRef"
    :model="formData"
    :rules="rules"
    class="login-form"
    hide-required-asterisk
    label-position="top"
    size="large"
    @submit.prevent
  >
    <LoginFormTitle
      :back="false"
      :description="t(social ? 'login.bindDesc' : 'login.titleDesc')"
      :title="t(social ? 'login.bindTitle' : 'login.title')"
    />
    <LoginTenant v-model="formData.tenantId" :list="tenantList" />
    <ElFormItem :label="t('login.username')" prop="username">
      <ElInput v-model="formData.username" autocomplete="username" autofocus />
    </ElFormItem>
    <ElFormItem :label="t('login.password')" prop="password">
      <ElInput
        v-model="formData.password"
        autocomplete="current-password"
        show-password
        type="password"
        @keyup.enter.stop="handleSubmit"
      />
    </ElFormItem>
    <div class="login-form__options">
      <ElCheckbox v-model="formData.rememberMe">{{ t('login.remember') }}</ElCheckbox>
      <ElButton link type="primary" @click="setLoginState(LoginStateEnum.RESET_PASSWORD)">
        {{ t('login.forgetPassword') }}
      </ElButton>
    </div>
    <ElButton :loading="loading" class="login-submit" type="primary" @click="handleSubmit">
      {{ t(social ? 'login.bindSubmit' : 'login.login') }}
    </ElButton>

    <template v-if="!social">
      <ElDivider>{{ t('login.otherLogin') }}</ElDivider>
      <div class="login-form__methods">
        <ElButton @click="setLoginState(LoginStateEnum.MOBILE)">
          <Icon :size="16" icon="lucide:smartphone" />
          {{ t('login.btnMobile') }}
        </ElButton>
        <ElButton @click="handleQrCode">
          <Icon :size="16" icon="lucide:qr-code" />
          {{ t('login.btnQRCode') }}
        </ElButton>
        <ElButton v-for="item in socialList" :key="item.type" @click="handleSocial(item.type)">
          <Icon :icon="item.icon" :size="17" />
          {{ item.title }}
        </ElButton>
      </div>
      <p class="login-form__register">
        {{ t('login.noAccount') }}
        <ElButton link type="primary" @click="setLoginState(LoginStateEnum.REGISTER)">
          {{ t('login.btnRegister') }}
        </ElButton>
      </p>
    </template>

    <Verify
      v-if="captchaEnable"
      ref="verifyRef"
      :captcha-type="captchaType"
      :img-size="captchaSize"
      mode="pop"
      @success="handleLogin"
    />
  </ElForm>
</template>

<style lang="scss" scoped>
.login-form {
  &__options {
    display: flex;
    margin: -6px 0 14px;
    align-items: center;
    justify-content: space-between;
  }

  &__methods {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 10px;

    .el-button {
      width: 100%;
      height: 40px;
      margin: 0;
    }
  }

  &__register {
    display: flex;
    margin: 24px 0 0;
    font-size: 14px;
    color: var(--el-text-color-secondary);
    align-items: center;
    justify-content: center;
    gap: 6px;
  }

  :deep(.el-divider) {
    margin: 28px 0 20px;
  }

  :deep(.el-divider__text) {
    padding: 0 12px;
    font-size: 13px;
    font-weight: 400;
    color: var(--el-text-color-secondary);
    background: var(--login-bg-color);
  }
}
</style>
