<!-- 空状态：说明为什么是空的、下一步做什么；操作按钮放默认插槽 -->
<script lang="ts" setup>
defineOptions({ name: 'EmptyState' })

withDefaults(
  defineProps<{
    icon?: string
    title?: string
    description?: string
    compact?: boolean // 卡片内的小块空状态
  }>(),
  { icon: 'lucide:inbox', title: '暂无数据', description: '' }
)
</script>

<template>
  <div :class="{ 'is-compact': compact }" class="empty-state">
    <Icon :icon="icon" :size="compact ? 20 : 26" />
    <strong>{{ title }}</strong>
    <p v-if="description">{{ description }}</p>
    <div v-if="$slots.default" class="empty-state__actions"><slot></slot></div>
  </div>
</template>

<style lang="scss" scoped>
.empty-state {
  display: flex;
  padding: 48px 24px;
  color: var(--el-text-color-placeholder);
  text-align: center;
  flex-direction: column;
  align-items: center;
  gap: 4px;

  strong {
    margin-top: 8px;
    font-size: 14px;
    font-weight: 500;
    line-height: 20px;
    color: var(--el-text-color-regular);
  }

  p {
    max-width: 360px;
    margin: 0;
    font-size: 13px;
    line-height: 20px;
    color: var(--el-text-color-secondary);
    text-wrap: balance;
  }

  &__actions {
    display: flex;
    margin-top: 12px;
    gap: 8px;
  }

  &.is-compact {
    padding: 24px 16px;

    strong {
      margin-top: 4px;
      font-size: 13px;
      font-weight: 400;
      color: var(--el-text-color-secondary);
    }
  }
}
</style>
