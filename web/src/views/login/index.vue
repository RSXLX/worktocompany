<!-- 登录页：账号、手机、扫码、注册、重置密码和第三方应用授权共用一个外壳，按当前状态显示其中一个 -->
<script lang="ts" setup>
import { LoginLayout } from './components'
import ForgetPasswordForm from './modules/forget-password-form.vue'
import LoginForm from './modules/login-form.vue'
import MobileForm from './modules/mobile-form.vue'
import QrCodeForm from './modules/qr-code-form.vue'
import RegisterForm from './modules/register-form.vue'
import SSOLogin from './modules/sso-login.vue'
import { LoginStateEnum, useLoginState } from './use-login'

defineOptions({ name: 'Login' })

// 登录状态为模块级共享：每次进入登录页先回到账号登录，避免登出后仍停留在上次的注册、找回密码等表单。
// SSO 授权页由 SSOLogin 子组件在其后切换为 SSO 状态
useLoginState().setLoginState(LoginStateEnum.LOGIN)
</script>

<template>
  <LoginLayout>
    <LoginForm />
    <MobileForm />
    <QrCodeForm />
    <RegisterForm />
    <ForgetPasswordForm />
    <SSOLogin />
  </LoginLayout>
</template>
