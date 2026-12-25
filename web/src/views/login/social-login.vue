<!-- 第三方登录的回调页：已绑定时直接进入系统，未绑定时登录账号并绑定 -->
<script lang="ts" setup>
import { socialLogin } from '@/api/login'
import router from '@/router'
import { getQueryParam } from '@/utils'
import { clearSocialCallback, getSocialCallback } from '@/utils/social'

import { LoginLayout } from './components'
import LoginForm from './modules/login-form.vue'
import { LoginStateEnum, useEnterSystem, useLoginState } from './use-login'

defineOptions({ name: 'SocialLogin' })

useLoginState().setLoginState(LoginStateEnum.LOGIN)
const enterSystem = useEnterSystem()

// 第三方登录回调的参数：读取后清理地址栏，避免 code 泄露或重复使用
// type、redirect 由 modules/login-form.vue 整体 encode 过一次，getQueryParam 会先 decode 再取值
const social = { type: getQueryParam('type'), ...getSocialCallback() }
const redirect = getQueryParam('redirect')
clearSocialCallback(router.options.history)

/** 初始化：先尝试直接登录，账号未绑定时接口返回错误，留在本页登录并绑定 */
onMounted(async () => {
  // 缺少回调参数（例如说，清理地址栏后刷新、直接访问），无法第三方登录，退回登录页，并保留 redirect
  if (!social.type || !social.code || !social.state) {
    router.replace({ path: '/login', query: redirect ? { redirect } : {} })
    return
  }
  await enterSystem(await socialLogin(social.type, social.code, social.state), redirect)
})
</script>

<template>
  <LoginLayout>
    <LoginForm :redirect="redirect" :social="social" />
  </LoginLayout>
</template>
