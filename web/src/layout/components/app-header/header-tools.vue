<!-- 顶栏右侧工具：账套、搜索、外观、即时通讯、设置 -->
<script lang="ts" setup>
import { useCommandPalette } from '@/components/command-palette'
import { useSetting } from '@/layout/components/setting'
import { useAppStore } from '@/store/modules/app'
import { openWindow } from '@/utils/window'
import { FmsAccountSetSwitch } from '@/views/fms/components/account-set'

defineOptions({ name: 'HeaderTools' })

defineProps<{ search?: boolean }>()

const { t } = useI18n()
const router = useRouter()
const appStore = useAppStore()
const { openPalette, shortcut } = useCommandPalette()
const { openSetting } = useSetting()

const hideSetting = import.meta.env.VITE_HIDE_GLOBAL_SETTING === 'true'

const themeLabel = computed(() => t(appStore.getIsDark ? 'layout.useLight' : 'layout.useDark'))

/** 即时通讯是全屏页面，在新标签页打开，不挤掉正在使用的页面 */
function openChat() {
  openWindow(router.resolve({ name: 'ImHome' }).href)
}
</script>

<template>
  <div class="v-header-tools">
    <FmsAccountSetSwitch />
    <button
      v-if="search"
      :aria-label="t('nav.search')"
      :title="`${t('nav.search')} ${shortcut}`"
      class="v-header-button"
      type="button"
      @click="openPalette"
    >
      <Icon :size="17" icon="lucide:search" />
    </button>
    <button
      :aria-label="themeLabel"
      :title="themeLabel"
      class="v-header-button"
      type="button"
      @click="appStore.setIsDark(!appStore.getIsDark)"
    >
      <Icon :icon="appStore.getIsDark ? 'lucide:sun' : 'lucide:moon'" :size="17" />
    </button>
    <button
      :aria-label="t('layout.openChat')"
      :title="t('layout.openChat')"
      class="v-header-button"
      type="button"
      @click="openChat"
    >
      <Icon :size="17" icon="lucide:message-circle" />
    </button>
    <button
      v-if="!hideSetting"
      :aria-label="t('setting.projectSetting')"
      :title="t('setting.projectSetting')"
      class="v-header-button lt-md:!hidden"
      type="button"
      @click="openSetting"
    >
      <Icon :size="17" icon="lucide:sliders-horizontal" />
    </button>
  </div>
</template>

<style lang="scss" scoped>
.v-header-tools {
  display: flex;
  height: 100%;
  flex: none;
  align-items: center;
  gap: 2px;
}
</style>
