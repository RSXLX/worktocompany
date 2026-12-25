<!-- 登录页外壳：左侧表单，右侧产品示意；宽度不足时只显示表单 -->
<script lang="ts" setup>
import { useLocale } from '@/hooks/web/useLocale'
import { useAppStore } from '@/store/modules/app'
import { useLocaleStore } from '@/store/modules/locale'

import LoginPreview from './login-preview.vue'

defineOptions({ name: 'LoginLayout' })

const { t } = useI18n()
const appStore = useAppStore()
const localeStore = useLocaleStore()
const { changeLocale } = useLocale()

const themeLabel = computed(() => t(appStore.getIsDark ? 'layout.useLight' : 'layout.useDark'))

/** 下一个语言：按钮显示它的名称，点击切换 */
const nextLocale = computed(() => {
  const list = localeStore.getLocaleMap
  const index = list.findIndex((item) => item.lang === localeStore.getCurrentLocale.lang)
  return list[(index + 1) % list.length]
})
</script>

<template>
  <div class="v-login">
    <div class="v-login__side">
      <header class="v-login__header">
        <span class="v-login__brand">
          <img alt="" src="/logo.svg" />
          {{ appStore.getTitle }}
        </span>
        <div class="v-login__tools">
          <button type="button" @click="changeLocale(nextLocale.lang)">
            <Icon :size="16" icon="lucide:languages" />
            {{ nextLocale.name }}
          </button>
          <button
            :aria-label="themeLabel"
            :title="themeLabel"
            type="button"
            @click="appStore.setIsDark(!appStore.getIsDark)"
          >
            <Icon :icon="appStore.getIsDark ? 'lucide:sun' : 'lucide:moon'" :size="16" />
          </button>
        </div>
      </header>
      <main class="v-login__stage">
        <slot></slot>
      </main>
    </div>
    <aside aria-hidden="true" class="v-login__panel">
      <LoginPreview />
    </aside>
  </div>
</template>

<style lang="scss" scoped>
$prefix-cls: #{$namespace}-login;

.#{$prefix-cls} {
  display: grid;
  height: 100%;
  min-height: 100vh;
  background: var(--login-bg-color);
  grid-template-columns: minmax(420px, 1fr) minmax(0, 1.25fr);

  // 注册、找回密码等较长的表单在矮窗口里滚动，右侧示意保持不动
  &__side {
    display: flex;
    height: 100vh;
    min-width: 0;
    overflow-y: auto;
    flex-direction: column;
  }

  &__header {
    display: flex;
    padding: 20px 28px;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
  }

  &__brand {
    display: flex;
    font-size: 15px;
    font-weight: 600;
    color: var(--el-text-color-primary);
    align-items: center;
    gap: 10px;

    img {
      width: 28px;
      height: 28px;
    }
  }

  &__tools {
    display: flex;
    gap: 2px;

    button {
      display: flex;
      height: 32px;
      min-width: 32px;
      padding: 0 8px;
      font: inherit;
      font-size: 13px;
      color: var(--el-text-color-regular);
      cursor: pointer;
      background: transparent;
      border: 0;
      border-radius: var(--app-radius);
      align-items: center;
      justify-content: center;
      gap: 6px;

      &:hover {
        color: var(--el-text-color-primary);
        background: var(--left-menu-hover-color);
      }

      &:focus-visible {
        outline: 2px solid var(--app-focus-color);
      }
    }
  }

  &__stage {
    display: flex;
    width: 100%;
    max-width: 408px;
    padding: 24px 24px 72px;
    margin: auto;
    flex-direction: column;
  }

  &__panel {
    min-width: 0;
    margin: 8px 8px 8px 0;
    overflow: hidden;
    background: var(--app-panel-color);
    border-radius: var(--app-radius-xl);
    box-shadow: var(--layout-shadow);
  }

  :deep(.login-form) {
    .#{$elNamespace}-form-item {
      margin-bottom: 22px;
    }

    .#{$elNamespace}-form-item__label {
      margin-bottom: 6px;
      line-height: 20px;
    }

    .#{$elNamespace}-form-item__error {
      padding-top: 3px;
    }

    .#{$elNamespace}-input,
    .#{$elNamespace}-select {
      --el-component-size-large: 42px;
    }
  }

  :deep(.login-submit) {
    width: 100%;
    height: 42px;
    margin-top: 4px;
    font-size: 15px;
  }
}

@media (width < 1024px) {
  .#{$prefix-cls} {
    grid-template-columns: minmax(0, 1fr);

    &__panel {
      display: none;
    }
  }
}

@media (width < 480px) {
  .#{$prefix-cls} {
    &__header {
      padding: 16px 20px;
    }

    &__stage {
      padding: 16px 20px 48px;
      margin-top: 0;
    }
  }
}
</style>
