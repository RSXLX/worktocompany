<!-- 人员：头像 + 姓名，可带部门等说明 -->
<script lang="ts" setup>
defineOptions({ name: 'UserChip' })

withDefaults(
  defineProps<{
    name?: string
    src?: string
    sub?: string // 第二行说明，如部门、时间
    size?: number // 头像尺寸
  }>(),
  { name: '', src: '', sub: '', size: 24 }
)
</script>

<template>
  <span class="user-chip">
    <UserAvatar :name="name" :size="size" :src="src" />
    <span class="user-chip__text">
      <span class="user-chip__name">{{ name || '—' }}</span>
      <span v-if="sub || $slots.default" class="user-chip__sub">
        <slot>{{ sub }}</slot>
      </span>
    </span>
  </span>
</template>

<style lang="scss" scoped>
.user-chip {
  display: inline-flex;
  max-width: 100%;
  min-width: 0;
  vertical-align: middle;
  align-items: center;
  gap: 8px;

  &__text {
    display: grid;
    min-width: 0;
  }

  &__name,
  &__sub {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &__name {
    line-height: 20px;
  }

  &__sub {
    font-size: 12px;
    line-height: 17px;
    color: var(--el-text-color-secondary);
  }
}
</style>
