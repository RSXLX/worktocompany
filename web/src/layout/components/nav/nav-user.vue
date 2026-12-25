<!-- 当前用户：头像、姓名与账号菜单 -->
<script lang="ts" setup>
import type { ThemeMode } from '@/types/layout'

import { useLocale } from '@/hooks/web/useLocale'
import { useLockScreen } from '@/hooks/web/useLockScreen'
import { useLogout } from '@/hooks/web/useLogout'
import { useSetting } from '@/layout/components/setting'
import { useAppStore } from '@/store/modules/app'
import { useLocaleStore } from '@/store/modules/locale'
import { useUserStore } from '@/store/modules/user'

defineOptions({ name: 'NavUser' })

const props = withDefaults(
  defineProps<{
    compact?: boolean // 只显示头像
    placement?: string
  }>(),
  {
    placement: 'top-start'
  }
)

const { t } = useI18n()
const router = useRouter()
const appStore = useAppStore()
const userStore = useUserStore()
const localeStore = useLocaleStore()
const { changeLocale } = useLocale()
const { openLockDialog } = useLockScreen()
const { openSetting } = useSetting()
const { logout } = useLogout()

const hideSetting = import.meta.env.VITE_HIDE_GLOBAL_SETTING === 'true'
const nickname = computed(() => userStore.getUser.nickname)

const THEME_MODES: { value: ThemeMode; icon: string; label: string }[] = [
  { value: 'light', icon: 'lucide:sun', label: 'setting.light' },
  { value: 'dark', icon: 'lucide:moon', label: 'setting.dark' },
  { value: 'system', icon: 'lucide:monitor', label: 'setting.system' }
]

const visible = ref(false)

/** 执行菜单项并收起 */
function run(action: () => unknown) {
  visible.value = false
  action()
}
</script>

<template>
  <ElPopover
    v-model:visible="visible"
    :placement="props.placement as any"
    :show-arrow="false"
    :width="232"
    popper-class="v-nav-user-popper"
    trigger="click"
  >
    <template #reference>
      <button
        :aria-label="t('nav.account')"
        :class="{ 'is-compact': compact }"
        :title="compact ? nickname : undefined"
        class="v-nav-user"
        type="button"
      >
        <UserAvatar :name="nickname" :size="28" :src="userStore.getUser.avatar" />
        <template v-if="!compact">
          <span class="v-nav-user__name">{{ nickname }}</span>
          <Icon :size="14" class="v-nav-user__arrow" icon="lucide:chevrons-up-down" />
        </template>
      </button>
    </template>

    <div class="v-nav-user-menu">
      <button type="button" @click="run(() => router.push('/user/profile'))">
        <Icon icon="lucide:user-round" />{{ t('common.profile') }}
      </button>
      <button type="button" @click="run(() => router.push({ name: 'MyNotifyMessage' }))">
        <Icon icon="lucide:bell" />{{ t('layout.message') }}
      </button>
      <button v-if="!hideSetting" type="button" @click="run(openSetting)">
        <Icon icon="lucide:sliders-horizontal" />{{ t('setting.projectSetting') }}
      </button>
      <hr />
      <div class="v-nav-user-menu__row">
        <span>{{ t('setting.theme') }}</span>
        <div class="v-nav-user-menu__segment">
          <button
            v-for="item in THEME_MODES"
            :key="item.value"
            :aria-label="t(item.label)"
            :aria-pressed="appStore.getThemeMode === item.value"
            :class="{ 'is-active': appStore.getThemeMode === item.value }"
            :title="t(item.label)"
            type="button"
            @click="appStore.setThemeMode(item.value)"
          >
            <Icon :icon="item.icon" :size="14" />
          </button>
        </div>
      </div>
      <div class="v-nav-user-menu__row">
        <span>{{ t('nav.language') }}</span>
        <div class="v-nav-user-menu__segment">
          <button
            v-for="item in localeStore.getLocaleMap"
            :key="item.lang"
            :aria-pressed="localeStore.getCurrentLocale.lang === item.lang"
            :class="{ 'is-active': localeStore.getCurrentLocale.lang === item.lang }"
            :title="item.name"
            type="button"
            @click="changeLocale(item.lang)"
          >
            {{ item.lang === 'zh-CN' ? '中' : 'EN' }}
          </button>
        </div>
      </div>
      <hr />
      <button type="button" @click="run(openLockDialog)">
        <Icon icon="lucide:lock" />{{ t('lock.lockScreen') }}
      </button>
      <button type="button" @click="run(logout)">
        <Icon icon="lucide:log-out" />{{ t('common.loginOut') }}
      </button>
    </div>
  </ElPopover>
</template>

<style lang="scss" scoped>
.v-nav-user {
  display: flex;
  width: 100%;
  height: 44px;
  min-width: 0;
  padding: 0 8px;
  font: inherit;
  color: var(--left-menu-text-active-color);
  text-align: left;
  cursor: pointer;
  background: transparent;
  border: 0;
  border-radius: 10px;
  box-sizing: border-box;
  transition: background-color var(--transition-time-02);
  align-items: center;
  gap: 10px;

  &:hover {
    background: var(--left-menu-hover-color);
  }

  &:focus-visible {
    outline: 2px solid var(--app-focus-color);
    outline-offset: -2px;
  }

  &.is-compact {
    width: 44px;
    justify-content: center;
  }

  &__name {
    flex: 1;
    min-width: 0;
    overflow: hidden;
    font-size: 14px;
    font-weight: 500;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &__arrow {
    flex: none;
    color: var(--left-menu-muted-color);
  }
}

.v-nav-user-menu {
  button {
    font: inherit;
    font-size: 14px;
    color: var(--el-text-color-primary);
    cursor: pointer;
    background: transparent;
    border: 0;
  }

  > button {
    display: flex;
    width: 100%;
    height: 34px;
    padding: 0 8px;
    text-align: left;
    border-radius: var(--app-radius-sm);
    align-items: center;
    gap: 10px;

    &:hover,
    &:focus-visible {
      background: var(--el-fill-color-light);
      outline: none;
    }
  }

  hr {
    margin: 6px 0;
    border: 0;
    border-top: 1px solid var(--el-border-color-lighter);
  }

  &__row {
    display: flex;
    height: 38px;
    padding: 0 4px 0 8px;
    font-size: 14px;
    color: var(--el-text-color-primary);
    align-items: center;
    justify-content: space-between;
  }

  &__segment {
    display: flex;
    padding: 2px;
    background: var(--el-fill-color);
    border-radius: var(--app-radius);

    button {
      display: grid;
      height: 24px;
      min-width: 30px;
      padding: 0 6px;
      font-size: 12px;
      color: var(--el-text-color-secondary);
      border-radius: var(--app-radius-sm);
      place-items: center;

      &.is-active {
        color: var(--el-text-color-primary);
        background: var(--app-surface-color);
        box-shadow: var(--app-shadow-sm);
      }

      &:focus-visible {
        outline: 2px solid var(--app-focus-color);
      }
    }
  }
}
</style>
