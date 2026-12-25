<!-- 公司信息：标志、公司名称；有权限时点击切换公司 -->
<script lang="ts" setup>
import { useAppStore } from '@/store/modules/app'

import { useTenant } from './use-tenant'

defineOptions({ name: 'WorkspaceTile' })

defineProps<{ compact?: boolean }>()

const SEARCHABLE_COUNT = 8 // 公司多于该数量时显示搜索框

const { t } = useI18n()
const router = useRouter()
const appStore = useAppStore()
const { tenants, tenantId, tenantName, canSwitch, switchTenant } = useTenant()

const subtitle = import.meta.env.VITE_APP_SUBTITLE
const title = computed(() => tenantName.value || appStore.getTitle)

const visible = ref(false)
const keyword = ref('')
const options = computed(() =>
  tenants.value.filter((item) => item.name.toLowerCase().includes(keyword.value.toLowerCase()))
)

function handleSelect(tenant: (typeof options.value)[number]) {
  visible.value = false
  switchTenant(tenant)
}
</script>

<template>
  <ElPopover
    v-model:visible="visible"
    :disabled="!canSwitch"
    :show-arrow="false"
    :width="248"
    placement="bottom-start"
    trigger="click"
    @hide="keyword = ''"
  >
    <template #reference>
      <button
        :aria-label="canSwitch ? t('nav.switchTenant') : title"
        :class="{ 'is-compact': compact }"
        :title="compact ? title : undefined"
        class="v-workspace-tile"
        type="button"
        @click="!canSwitch && router.push('/')"
      >
        <img alt="" class="v-workspace-tile__logo" src="/logo.svg" />
        <template v-if="!compact">
          <span class="v-workspace-tile__text">
            <strong>{{ title }}</strong>
            <small>{{ subtitle }}</small>
          </span>
          <Icon
            v-if="canSwitch"
            :size="14"
            class="v-workspace-tile__arrow"
            icon="lucide:chevrons-up-down"
          />
        </template>
      </button>
    </template>
    <ElInput
      v-if="tenants.length > SEARCHABLE_COUNT"
      v-model="keyword"
      :placeholder="t('nav.searchTenant')"
      class="mb-6px"
      clearable
    />
    <p v-else class="v-workspace-list__label">{{ t('nav.switchTenant') }}</p>
    <ElScrollbar max-height="280px">
      <button
        v-for="item in options"
        :key="item.id"
        :class="{ 'is-active': item.id === tenantId }"
        class="v-workspace-list__item"
        type="button"
        @click="handleSelect(item)"
      >
        <span class="truncate">{{ item.name }}</span>
        <Icon v-if="item.id === tenantId" :size="15" icon="lucide:check" />
      </button>
    </ElScrollbar>
  </ElPopover>
</template>

<style lang="scss" scoped>
.v-workspace-tile {
  display: flex;
  width: 100%;
  height: 44px;
  min-width: 0;
  padding: 0 8px;
  font: inherit;
  color: var(--logo-title-text-color);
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

  &__logo {
    flex: none;
    width: 28px;
    height: 28px;
  }

  &__text {
    display: flex;
    min-width: 0;
    flex: 1;
    flex-direction: column;
    line-height: 1.3;

    strong,
    small {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    strong {
      font-size: 14px;
      font-weight: 600;
    }

    small {
      font-size: 12px;
      color: var(--left-menu-muted-color);
    }
  }

  &__arrow {
    flex: none;
    color: var(--left-menu-muted-color);
  }
}

.v-workspace-list {
  &__label {
    padding: 2px 8px 6px;
    margin: 0;
    font-size: 12px;
    color: var(--el-text-color-secondary);
  }

  &__item {
    display: flex;
    width: 100%;
    height: 34px;
    padding: 0 8px;
    font: inherit;
    font-size: 14px;
    color: var(--el-text-color-primary);
    text-align: left;
    cursor: pointer;
    background: transparent;
    border: 0;
    border-radius: var(--app-radius-sm);
    align-items: center;
    justify-content: space-between;
    gap: 8px;

    &:hover,
    &:focus-visible {
      background: var(--el-fill-color-light);
      outline: none;
    }

    &.is-active {
      font-weight: 500;
    }
  }
}
</style>
