<!-- 登录表单的标题；账号登录以外的表单带返回按钮 -->
<script lang="ts" setup>
import { useLoginState } from '../use-login'

defineOptions({ name: 'LoginFormTitle' })

withDefaults(
  defineProps<{
    title: string
    description?: string
    back?: boolean // 是否显示「返回登录」
  }>(),
  { description: '', back: true }
)

const { t } = useI18n()
const { handleBackLogin } = useLoginState()
</script>

<template>
  <header class="login-form-title">
    <button v-if="back" class="login-form-title__back" type="button" @click="handleBackLogin">
      <Icon :size="15" icon="lucide:arrow-left" />
      {{ t('login.backLogin') }}
    </button>
    <h1>{{ title }}</h1>
    <p v-if="description">{{ description }}</p>
  </header>
</template>

<style lang="scss" scoped>
.login-form-title {
  margin-bottom: 28px;

  &__back {
    display: inline-flex;
    padding: 4px 8px 4px 6px;
    margin: 0 0 16px -6px;
    font: inherit;
    font-size: 13px;
    line-height: 20px;
    color: var(--el-text-color-secondary);
    cursor: pointer;
    background: transparent;
    border: 0;
    border-radius: 6px;
    align-items: center;
    gap: 6px;

    &:hover {
      color: var(--el-text-color-primary);
      background: var(--left-menu-hover-color);
    }

    &:focus-visible {
      outline: 2px solid var(--app-focus-color);
    }
  }

  h1 {
    margin: 0;
    font-size: 26px;
    font-weight: 600;
    line-height: 34px;
    letter-spacing: -0.02em;
    color: var(--el-text-color-primary);
  }

  p {
    margin: 6px 0 0;
    font-size: 14px;
    line-height: 22px;
    color: var(--el-text-color-secondary);
  }
}
</style>
