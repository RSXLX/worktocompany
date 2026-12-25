<!-- 错误页：403 无权限、404 页面不存在、500 服务器错误 -->
<script lang="ts" setup>
defineOptions({ name: 'Error' })

// 原生运行时 props 声明，保留取值范围的运行时校验与默认 404
const props = defineProps({
  type: {
    type: String,
    default: '404',
    validator: (v: string) => ['404', '500', '403'].includes(v)
  }
})

const { t } = useI18n()
const router = useRouter()

const content = computed(() => {
  switch (props.type) {
    case '403':
      return {
        icon: 'lucide:lock',
        title: t('error.noPermission'),
        description: t('error.noPermissionDesc')
      }
    case '500':
      return {
        icon: 'lucide:server-off',
        title: t('error.serverError'),
        description: t('error.serverErrorDesc')
      }
    default:
      return {
        icon: 'lucide:file-question-mark',
        title: t('error.pageError'),
        description: t('error.pageErrorDesc')
      }
  }
})

const canBack = !!window.history.state?.back // 直接打开地址时没有上一页
</script>

<template>
  <section class="app-error">
    <IconTile :icon="content.icon" :size="52" class="app-error__icon" />
    <h1>{{ content.title }}</h1>
    <p>{{ content.description }}</p>
    <div>
      <ElButton v-if="canBack" @click="router.back()">{{ t('error.back') }}</ElButton>
      <ElButton type="primary" @click="router.push('/')">{{ t('error.returnToHome') }}</ElButton>
    </div>
  </section>
</template>

<style lang="scss" scoped>
.app-error {
  display: grid;
  min-height: var(--app-page-height, 100vh);
  padding: 24px 24px 12vh;
  text-align: center;
  align-content: center;
  justify-items: center;

  // 错误页直接铺在画布上，图标底色要比画布亮一档才看得见
  &__icon {
    background: var(--app-surface-color);
  }

  h1 {
    margin: 20px 0 0;
    font-size: 20px;
    font-weight: 600;
    line-height: 28px;
    letter-spacing: -0.01em;
    color: var(--el-text-color-primary);
  }

  p {
    max-width: 360px;
    margin: 6px 0 24px;
    font-size: 14px;
    line-height: 22px;
    color: var(--el-text-color-secondary);
  }
}
</style>
