<script lang="ts" setup>
import type { MenuItem } from '../index'

import { useMenuNavigate } from '../index'
import { getIconStyle } from '../tone'

defineOptions({
  name: 'MenuGrid',
})

withDefaults(defineProps<{
  menus: MenuItem[] // 菜单列表
  column?: number // 每行列数
}>(), {
  column: 4,
})

const { navigateToMenu } = useMenuNavigate()
</script>

<template>
  <view style="--wot-grid-item-padding: 12rpx 8rpx; --wot-grid-item-bg: transparent">
    <wd-grid :column="column" clickable :border="false">
      <wd-grid-item
        v-for="menu in menus"
        :key="menu.key"
        :text="menu.name"
        @click="navigateToMenu(menu)"
      >
        <template #icon>
          <view
            class="h-84rpx w-84rpx flex items-center justify-center rounded-24rpx"
            :style="getIconStyle(menu.iconColor)"
          >
            <wd-icon :name="menu.icon" size="42rpx" />
          </view>
        </template>
      </wd-grid-item>
    </wd-grid>
  </view>
</template>

<style lang="scss" scoped>
:deep(.wd-grid-item__text) {
  width: 100%;
  min-height: 40rpx;
  font-size: 24rpx;
  line-height: 32rpx;
  color: var(--app-text-color-primary);
  overflow: hidden;
  display: -webkit-box;
  white-space: normal;
  word-break: break-all;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
}
</style>
