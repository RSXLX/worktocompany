<!-- 用绑定的手机号重置密码 -->
<script lang="ts" setup>
import type { FormInstance, FormRules } from 'element-plus'

import { sendSmsCode, smsResetPassword } from '@/api/login'
import { Verify } from '@/components/captcha'

import { LoginFormTitle, LoginSmsCode, LoginTenant } from '../components'
import {
  getCaptchaSize,
  LoginStateEnum,
  useLoginState,
  useLoginTenant,
  useSmsCountdown
} from '../use-login'

defineOptions({ name: 'ForgetPasswordForm' })

const SMS_SCENE_RESET = 23 // 短信场景：管理后台重置密码

const { t } = useI18n()
const message = useMessage()
const { getLoginState, setLoginState } = useLoginState()
const { tenantList, loadTenantList, validateTenant } = useLoginTenant()
const { seconds, start } = useSmsCountdown()

const captchaEnable = import.meta.env.VITE_APP_CAPTCHA_ENABLE !== 'false'
const captchaType = 'blockPuzzle' // blockPuzzle 滑块 clickWord 点击文字 pictureWord 文字验证码
const captchaSize = getCaptchaSize()

const visible = computed(() => getLoginState.value === LoginStateEnum.RESET_PASSWORD)
const formRef = ref<FormInstance>()
const verifyRef = ref<InstanceType<typeof Verify>>()
const loading = ref(false)
const formData = reactive({
  tenantId: undefined as number | undefined,
  mobile: '',
  code: '',
  password: '',
  confirmPassword: ''
})

/** 校验两次输入的密码一致 */
function validateConfirm(_rule: unknown, value: string) {
  return value === formData.password
    ? Promise.resolve()
    : Promise.reject(new Error(t('login.passwordMismatch')))
}

const rules = computed<FormRules>(() => ({
  tenantId: [{ required: true, trigger: 'change', message: t('login.tenantPlaceholder') }],
  mobile: [{ required: true, len: 11, trigger: 'blur', message: t('login.mobileRule') }],
  code: [{ required: true, trigger: 'blur', message: t('common.required') }],
  password: [
    { required: true, trigger: 'blur', message: t('common.required') },
    { min: 4, max: 16, trigger: 'blur', message: t('login.passwordRule') }
  ],
  confirmPassword: [
    { required: true, trigger: 'blur', message: t('common.required') },
    { validator: validateConfirm, trigger: 'blur' }
  ]
}))

/** 获取短信验证码：开启图形验证码时先弹出 */
async function handleSendCode() {
  const valid = await formRef.value?.validateField('mobile', () => undefined)
  if (!valid) {
    return
  }
  if (captchaEnable) {
    verifyRef.value?.show()
  } else {
    await sendCode()
  }
}

/** 发送短信验证码 */
async function sendCode({ captchaVerification = '' } = {}) {
  if (!(await validateTenant(formRef.value, formData.tenantId))) {
    return
  }
  await sendSmsCode({ mobile: formData.mobile, scene: SMS_SCENE_RESET, captchaVerification })
  message.success(t('login.SmsSendMsg'))
  start()
}

/** 重置密码 */
async function handleReset() {
  const valid = await formRef.value?.validate(() => undefined)
  if (loading.value || !valid || !(await validateTenant(formRef.value, formData.tenantId))) {
    return
  }
  loading.value = true
  try {
    await smsResetPassword({
      mobile: formData.mobile,
      code: formData.code,
      password: formData.password
    })
    message.success(t('login.resetPasswordSuccess'))
    setLoginState(LoginStateEnum.LOGIN)
  } finally {
    loading.value = false
  }
}

/** 初始化 */
onMounted(async () => {
  formData.tenantId = await loadTenantList()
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
    <LoginFormTitle :description="t('login.resetDesc')" :title="t('login.resetPassword')" />
    <LoginTenant v-model="formData.tenantId" :list="tenantList" />
    <ElFormItem :label="t('login.mobileNumber')" prop="mobile">
      <ElInput v-model="formData.mobile" :maxlength="11" autocomplete="tel" inputmode="numeric" />
    </ElFormItem>
    <ElFormItem :label="t('login.code')" prop="code">
      <LoginSmsCode v-model="formData.code" :seconds="seconds" @send="handleSendCode" />
    </ElFormItem>
    <ElFormItem :label="t('login.newPassword')" prop="password">
      <InputPassword
        v-model="formData.password"
        :maxlength="16"
        :placeholder="t('login.passwordRule')"
        autocomplete="new-password"
        class="w-full"
        strength
      />
    </ElFormItem>
    <ElFormItem :label="t('login.checkPassword')" prop="confirmPassword">
      <ElInput
        v-model="formData.confirmPassword"
        :maxlength="16"
        autocomplete="new-password"
        show-password
        type="password"
        @keyup.enter="handleReset"
      />
    </ElFormItem>
    <ElButton :loading="loading" class="login-submit" type="primary" @click="handleReset">
      {{ t('login.resetPassword') }}
    </ElButton>
    <Verify
      v-if="captchaEnable"
      ref="verifyRef"
      :captcha-type="captchaType"
      :img-size="captchaSize"
      mode="pop"
      @success="sendCode"
    />
  </ElForm>
</template>
