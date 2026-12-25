<!-- 工作台列表的一行：左侧标记、标题与说明、右侧时间或状态 -->
<script lang="ts" setup>
defineOptions({ name: 'HomeRow' })

defineProps<{
  title: string
  desc?: string
  strong?: boolean // 未读等需要突出的标题
}>()
</script>

<template>
  <li>
    <button class="home-row" type="button">
      <slot name="lead"></slot>
      <span class="home-row__main">
        <span :class="{ 'is-strong': strong }" class="home-row__title">{{ title }}</span>
        <span v-if="desc" class="home-row__desc">{{ desc }}</span>
      </span>
      <span class="home-row__aside"><slot></slot></span>
    </button>
  </li>
</template>

<style lang="scss" scoped>
li {
  list-style: none;
}

.home-row {
  display: flex;
  width: 100%;
  min-width: 0;
  padding: 9px 12px;
  font: inherit;
  color: inherit;
  text-align: left;
  cursor: pointer;
  background: transparent;
  border: 0;
  border-radius: var(--app-radius);
  align-items: center;
  gap: 12px;

  &:hover {
    background: var(--el-fill-color-light);
  }

  &:focus-visible {
    outline: 2px solid var(--app-focus-color);
    outline-offset: -2px;
  }

  &__main {
    display: grid;
    min-width: 0;
    flex: 1;
  }

  &__title,
  &__desc {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &__title {
    font-size: 14px;
    line-height: 21px;
    color: var(--el-text-color-primary);

    &.is-strong {
      font-weight: 500;
    }
  }

  &__desc {
    font-size: 12px;
    line-height: 18px;
    color: var(--el-text-color-secondary);
  }

  &__aside {
    display: flex;
    font-size: 12px;
    font-variant-numeric: tabular-nums;
    color: var(--el-text-color-secondary);
    flex: none;
    align-items: center;
    gap: 8px;
  }
}
</style>
