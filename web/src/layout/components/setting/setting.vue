<!-- 外观设置：修改立即生效并保存在当前浏览器 -->
<script lang="ts" setup>
import type { AppPreferences } from '@/store/modules/app'
import type { LayoutType, ThemeMode } from '@/types/layout'

import { useClipboard } from '@vueuse/core'

import { THEME_COLORS } from '@/config/theme'
import { useWatermark } from '@/hooks/web/useWatermark'
import { useAppStore } from '@/store/modules/app'

import LayoutPreview from './layout-preview.vue'
import { useSetting } from './use-setting'

defineOptions({ name: 'Setting' })

const { t } = useI18n()
const message = useMessage()
const appStore = useAppStore()
const { drawerVisible } = useSetting()
const { setWatermark, clear: clearWatermark } = useWatermark()

const THEME_MODES: { value: ThemeMode; icon: string; label: string }[] = [
  { value: 'light', icon: 'lucide:sun', label: 'setting.light' },
  { value: 'dark', icon: 'lucide:moon', label: 'setting.dark' },
  { value: 'system', icon: 'lucide:monitor', label: 'setting.system' }
]

const LAYOUTS: { value: LayoutType; label: string }[] = [
  { value: 'sidebar', label: 'setting.layoutSidebar' },
  { value: 'dual', label: 'setting.layoutDual' },
  { value: 'top', label: 'setting.layoutTop' }
]

type SwitchKey = 'tagsView' | 'pageHeader' | 'uniqueOpened' | 'footer' | 'greyMode'

const SWITCHES: { key: SwitchKey; label: string; tip: string }[] = [
  { key: 'tagsView', label: 'setting.tagsView', tip: 'setting.tagsViewTip' },
  { key: 'pageHeader', label: 'setting.pageHeader', tip: 'setting.pageHeaderTip' },
  { key: 'uniqueOpened', label: 'setting.uniqueOpened', tip: 'setting.uniqueOpenedTip' },
  { key: 'footer', label: 'setting.footer', tip: 'setting.footerTip' },
  { key: 'greyMode', label: 'setting.greyMode', tip: 'setting.greyModeTip' }
]

const preferences = computed(() => appStore.preferences)

function update(value: Partial<AppPreferences>) {
  appStore.setPreferences(value)
}

/** 水印随设置更新；刷新页面后按保存的文字恢复 */
watch(
  () => preferences.value.watermark,
  (text) => (text ? setWatermark(text) : clearWatermark()),
  { immediate: true }
)

const { copy, isSupported } = useClipboard({ legacy: true })

/** 复制当前偏好，可粘贴到 store/modules/app.ts 的 DEFAULT_PREFERENCES 作为默认值 */
async function copyConfig() {
  if (!isSupported.value) {
    message.error(t('setting.copyFailed'))
    return
  }
  await copy(JSON.stringify(preferences.value, null, 2))
  message.success(t('setting.copySuccess'))
}
</script>

<template>
  <ElDrawer
    v-model="drawerVisible"
    :title="t('setting.projectSetting')"
    append-to-body
    class="v-setting"
    size="min(380px, 100vw)"
  >
    <section>
      <h3>{{ t('setting.theme') }}</h3>
      <div class="v-setting__modes" role="radiogroup" :aria-label="t('setting.theme')">
        <button
          v-for="item in THEME_MODES"
          :key="item.value"
          :aria-checked="appStore.getThemeMode === item.value"
          :class="{ 'is-active': appStore.getThemeMode === item.value }"
          role="radio"
          type="button"
          @click="appStore.setThemeMode(item.value)"
        >
          <Icon :icon="item.icon" :size="17" />
          {{ t(item.label) }}
        </button>
      </div>
    </section>

    <section>
      <h3>{{ t('setting.themeColor') }}</h3>
      <div class="v-setting__colors" role="radiogroup" :aria-label="t('setting.themeColor')">
        <button
          v-for="item in THEME_COLORS"
          :key="item.key"
          :aria-checked="preferences.themeColor === item.key"
          :aria-label="t(item.title)"
          :class="{ 'is-active': preferences.themeColor === item.key }"
          :style="{ '--swatch-color': appStore.getIsDark ? item.dark : item.light }"
          :title="t(item.title)"
          role="radio"
          type="button"
          @click="update({ themeColor: item.key })"
        >
          <span></span>
        </button>
      </div>
    </section>

    <section v-if="!appStore.getMobile">
      <h3>{{ t('setting.layout') }}</h3>
      <div class="v-setting__layouts" role="radiogroup" :aria-label="t('setting.layout')">
        <button
          v-for="item in LAYOUTS"
          :key="item.value"
          :aria-checked="preferences.layout === item.value"
          :class="{ 'is-active': preferences.layout === item.value }"
          role="radio"
          type="button"
          @click="update({ layout: item.value })"
        >
          <LayoutPreview :layout="item.value" />
          {{ t(item.label) }}
        </button>
      </div>
    </section>

    <section>
      <h3>{{ t('setting.interfaceDisplay') }}</h3>
      <div class="v-setting__rows">
        <div class="v-setting__row">
          <span>
            <strong>{{ t('setting.size') }}</strong>
            <small>{{ t('setting.sizeTip') }}</small>
          </span>
          <ElSelect
            :aria-label="t('setting.size')"
            :model-value="preferences.currentSize"
            class="!w-88px"
            @update:model-value="update({ currentSize: $event })"
          >
            <ElOption
              v-for="size in appStore.getSizeMap"
              :key="size"
              :label="t(`size.${size}`)"
              :value="size"
            />
          </ElSelect>
        </div>
        <label v-for="item in SWITCHES" :key="item.key" class="v-setting__row">
          <span>
            <strong>{{ t(item.label) }}</strong>
            <small>{{ t(item.tip) }}</small>
          </span>
          <ElSwitch
            :model-value="preferences[item.key]"
            @update:model-value="update({ [item.key]: $event })"
          />
        </label>
        <div class="v-setting__row">
          <span>
            <strong>{{ t('watermark.watermark') }}</strong>
            <small>{{ t('setting.watermarkTip') }}</small>
          </span>
          <ElInput
            :aria-label="t('watermark.watermark')"
            :model-value="preferences.watermark"
            class="!w-140px"
            clearable
            maxlength="20"
            @update:model-value="update({ watermark: $event })"
          />
        </div>
      </div>
    </section>

    <template #footer>
      <div class="v-setting__footer">
        <ElButton @click="copyConfig">{{ t('setting.copy') }}</ElButton>
        <ElButton @click="appStore.resetPreferences()">{{ t('setting.reset') }}</ElButton>
      </div>
    </template>
  </ElDrawer>
</template>

<style lang="scss">
// 抽屉挂在 body 下，这里不能用 scoped
.v-setting {
  section + section {
    margin-top: 28px;
  }

  h3 {
    margin: 0 0 10px;
    font-size: 13px;
    font-weight: 500;
    color: var(--el-text-color-secondary);
  }

  button[role='radio'] {
    font: inherit;
    font-size: 13px;
    color: var(--el-text-color-regular);
    cursor: pointer;
    background: transparent;
    border: 1px solid var(--el-border-color-light);
    border-radius: 10px;

    &:hover {
      border-color: var(--el-border-color-hover);
    }

    &:focus-visible {
      outline: 2px solid var(--app-focus-color);
      outline-offset: 2px;
    }

    &.is-active {
      font-weight: 500;
      color: var(--el-text-color-primary);
      border-color: var(--el-color-primary);
      box-shadow: inset 0 0 0 1px var(--el-color-primary);
    }
  }

  &__modes,
  &__layouts {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 10px;
  }

  &__modes button {
    display: flex;
    height: 40px;
    align-items: center;
    justify-content: center;
    gap: 8px;
  }

  &__layouts button {
    display: flex;
    padding: 8px 8px 9px;
    flex-direction: column;
    align-items: center;
    gap: 8px;
  }

  &__colors {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;

    button[role='radio'] {
      display: grid;
      width: 34px;
      height: 34px;
      padding: 0;
      border-color: transparent;
      border-radius: 50%;
      place-items: center;

      span {
        width: 22px;
        height: 22px;
        background: var(--swatch-color);
        border-radius: 50%;
      }

      &.is-active {
        border-color: var(--swatch-color);
        box-shadow: none;
      }
    }
  }

  &__rows {
    border: 1px solid var(--el-border-color-light);
    border-radius: var(--app-radius-lg);
  }

  &__row {
    display: flex;
    padding: 11px 14px;
    align-items: center;
    justify-content: space-between;
    gap: 16px;

    & + & {
      border-top: 1px solid var(--el-border-color-lighter);
    }

    > span {
      min-width: 0;
    }

    strong,
    small {
      display: block;
    }

    strong {
      font-size: 14px;
      font-weight: 500;
      line-height: 20px;
      color: var(--el-text-color-primary);
    }

    small {
      font-size: 12px;
      line-height: 18px;
      color: var(--el-text-color-secondary);
    }
  }

  &__footer {
    display: flex;
    justify-content: space-between;
  }
}
</style>
