<!-- 短信验证码输入框：右侧为获取按钮，发送后显示倒计时 -->
<script lang="ts" setup>
defineOptions({ name: 'LoginSmsCode' })

defineProps<{ seconds: number }>()

defineEmits<{ send: [] }>()

const code = defineModel<string>()

const { t } = useI18n()
</script>

<template>
  <ElInput
    v-model="code"
    :maxlength="6"
    :placeholder="t('login.codePlaceholder')"
    autocomplete="one-time-code"
    inputmode="numeric"
  >
    <template #suffix>
      <ElButton :disabled="seconds > 0" link type="primary" @click="$emit('send')">
        {{ seconds > 0 ? t('login.resendCode', { seconds }) : t('login.getSmsCode') }}
      </ElButton>
    </template>
  </ElInput>
</template>
