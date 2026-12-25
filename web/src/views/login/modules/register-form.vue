<!-- 注册账号 -->
<script lang="ts" setup>
import type { FormInstance, FormRules } from 'element-plus'

import { register } from '@/api/login'
import { Verify } from '@/components/captcha'
import { removeLoginForm } from '@/utils/auth'

import { LoginFormTitle, LoginTenant } from '../components'
import {
  getCaptchaSize,
  LoginStateEnum,
  useEnterSystem,
  useLoginState,
  useLoginTenant
} from '../use-login'

defineOptions({ name: 'RegisterForm' })

const { t } = useI18n()
const { getLoginState } = useLoginState()
const { tenantList, loadTenantList, validateTenant } = useLoginTenant()
const enterSystem = useEnterSystem()

const captchaEnable = import.meta.env.VITE_APP_CAPTCHA_ENABLE !== 'false'
const captchaType = 'blockPuzzle' // blockPuzzle 滑块 clickWord 点击文字 pictureWord 文字验证码
const captchaSize = getCaptchaSize()

const visible = computed(() => getLoginState.value === LoginStateEnum.REGISTER)
const formRef = ref<FormInstance>()
const verifyRef = ref<InstanceType<typeof Verify>>()
const loading = ref(false)
const formData = reactive({
  tenantId: undefined as number | undefined,
  username: '',
  nickname: '',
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
  username: [
    { required: true, trigger: 'blur', message: t('common.required') },
    { pattern: /^[a-z0-9]{4,30}$/i, trigger: 'blur', message: t('login.usernameRule') }
  ],
  nickname: [{ required: true, trigger: 'blur', message: t('common.required') }],
  password: [
    { required: true, trigger: 'blur', message: t('common.required') },
    { min: 4, max: 16, trigger: 'blur', message: t('login.passwordRule') }
  ],
  confirmPassword: [
    { required: true, trigger: 'blur', message: t('common.required') },
    { validator: validateConfirm, trigger: 'blur' }
  ]
}))

// 注册进行中的同步锁：点击与验证码 success 重复回调只触发一次注册
let pending = false

/** 点击注册：开启验证码时先弹出验证码 */
async function handleSubmit() {
  if (pending) {
    return
  }
  const valid = await formRef.value?.validate(() => undefined)
  if (!valid) {
    return
  }
  if (captchaEnable) {
    verifyRef.value?.show()
  } else {
    await handleRegister()
  }
}

/** 提交注册，成功后直接进入系统 */
async function handleRegister({ captchaVerification = '' } = {}) {
  if (pending) {
    return
  }
  pending = true
  loading.value = true
  try {
    if (!(await validateTenant(formRef.value, formData.tenantId))) {
      return
    }
    const token = await register({
      username: formData.username,
      nickname: formData.nickname,
      password: formData.password,
      captchaVerification
    })
    if (!token) {
      return
    }
    removeLoginForm()
    await enterSystem(token)
  } finally {
    pending = false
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
    <LoginFormTitle :description="t('login.registerDesc')" :title="t('login.registerTitle')" />
    <LoginTenant v-model="formData.tenantId" :list="tenantList" />
    <ElFormItem :label="t('login.username')" prop="username">
      <ElInput
        v-model="formData.username"
        :maxlength="30"
        :placeholder="t('login.usernameRule')"
        autocomplete="username"
      />
    </ElFormItem>
    <ElFormItem :label="t('login.nickname')" prop="nickname">
      <ElInput v-model="formData.nickname" :maxlength="30" autocomplete="name" />
    </ElFormItem>
    <ElFormItem :label="t('login.password')" prop="password">
      <ElInput
        v-model="formData.password"
        :maxlength="16"
        :placeholder="t('login.passwordRule')"
        autocomplete="new-password"
        show-password
        type="password"
      />
    </ElFormItem>
    <ElFormItem :label="t('login.checkPassword')" prop="confirmPassword">
      <ElInput
        v-model="formData.confirmPassword"
        :maxlength="16"
        autocomplete="new-password"
        show-password
        type="password"
        @keyup.enter="handleSubmit"
      />
    </ElFormItem>
    <ElButton :loading="loading" class="login-submit" type="primary" @click="handleSubmit">
      {{ t('login.register') }}
    </ElButton>
    <Verify
      v-if="captchaEnable"
      ref="verifyRef"
      :captcha-type="captchaType"
      :img-size="captchaSize"
      mode="pop"
      @success="handleRegister"
    />
  </ElForm>
</template>
