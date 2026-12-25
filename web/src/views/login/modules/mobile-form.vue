<!-- 手机验证码登录 -->
<script lang="ts" setup>
import type { FormInstance } from 'element-plus'

import { sendSmsCode, smsLogin } from '@/api/login'
import { useValidator } from '@/hooks/web/useValidator'

import { LoginFormTitle, LoginSmsCode, LoginTenant } from '../components'
import {
  LoginStateEnum,
  useEnterSystem,
  useLoginState,
  useLoginTenant,
  useSmsCountdown
} from '../use-login'

defineOptions({ name: 'MobileForm' })

const SMS_SCENE_LOGIN = 21 // 短信场景：管理后台登录

const { t } = useI18n()
const { required } = useValidator()
const message = useMessage()
const { getLoginState } = useLoginState()
const { tenantList, loadTenantList, validateTenant } = useLoginTenant()
const { seconds, start } = useSmsCountdown()
const enterSystem = useEnterSystem()

const visible = computed(() => getLoginState.value === LoginStateEnum.MOBILE)
const formRef = ref<FormInstance>()
const loading = ref(false)
const rules = {
  tenantId: [required()],
  mobile: [required()],
  code: [required()]
}
const formData = reactive({
  tenantId: undefined as number | undefined,
  mobile: '',
  code: ''
})

/** 发送短信验证码 */
async function handleSendCode() {
  const valid = await formRef.value?.validateField('mobile', () => undefined)
  if (!valid || !(await validateTenant(formRef.value, formData.tenantId))) {
    return
  }
  await sendSmsCode({ mobile: formData.mobile, scene: SMS_SCENE_LOGIN })
  message.success(t('login.SmsSendMsg'))
  start()
}

/** 登录 */
async function handleLogin() {
  const valid = await formRef.value?.validate(() => undefined)
  if (loading.value || !valid || !(await validateTenant(formRef.value, formData.tenantId))) {
    return
  }
  loading.value = true
  try {
    await enterSystem(await smsLogin({ mobile: formData.mobile, code: formData.code }))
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
    <LoginFormTitle :description="t('login.mobileDesc')" :title="t('login.mobileTitle')" />
    <LoginTenant v-model="formData.tenantId" :list="tenantList" />
    <ElFormItem :label="t('login.mobileNumber')" prop="mobile">
      <ElInput v-model="formData.mobile" :maxlength="11" autocomplete="tel" inputmode="numeric" />
    </ElFormItem>
    <ElFormItem :label="t('login.code')" prop="code">
      <LoginSmsCode
        v-model="formData.code"
        :seconds="seconds"
        @keyup.enter="handleLogin"
        @send="handleSendCode"
      />
    </ElFormItem>
    <ElButton :loading="loading" class="login-submit" type="primary" @click="handleLogin">
      {{ t('login.login') }}
    </ElButton>
  </ElForm>
</template>
