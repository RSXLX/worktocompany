<!--
  「此刻」列表的一行：头像或图标、标题、标签 + 说明，右侧状态与时间
  浮岛面板、工作台和消息列表共用
-->
<script lang="ts" setup>
import type { StatusTone } from '@/components/app-tag'
import type { IconTone } from '@/components/icon-tile'

defineOptions({ name: 'NowRow' })

defineProps<{
  title: string
  note?: string
  tag?: { label: string; icon?: string; tone?: IconTone }
  user?: { name?: string; src?: string } // 有人时显示头像，否则显示 icon
  icon?: string
  tone?: IconTone
  status?: { label: string; tone: StatusTone }
  time?: string
  fresh?: boolean // 未读、新到：浅绿底与光点
  active?: boolean // 键盘选中或正在查看
  expanded?: boolean // 说明显示全文
}>()
</script>

<template>
  <div :class="{ 'is-fresh': fresh, 'is-active': active, 'is-expanded': expanded }" class="now-row">
    <button :aria-current="active || undefined" class="now-row__hit" type="button">
      <span class="now-row__lead">
        <slot name="lead">
          <UserAvatar v-if="user" :name="user.name" :size="34" :src="user.src" />
          <IconTile v-else-if="icon" :icon="icon" :size="34" :tone="tone" />
        </slot>
        <i v-if="fresh"></i>
      </span>
      <span class="now-row__main">
        <strong>{{ title }}</strong>
        <span v-if="tag || note" class="now-row__sub">
          <AppTag v-if="tag" :icon="tag.icon" :label="tag.label" :tone="tag.tone" />
          <span v-if="note" class="now-row__note">{{ note }}</span>
        </span>
      </span>
      <span class="now-row__aside">
        <slot name="status">
          <StatusPill v-if="status" :label="status.label" :tone="status.tone" />
        </slot>
        <time v-if="time">{{ time }}</time>
      </span>
    </button>
    <div v-if="$slots.actions" class="now-row__actions"><slot name="actions"></slot></div>
  </div>
</template>

<style lang="scss" scoped>
.now-row {
  display: flex;
  min-width: 0;
  border-radius: 12px;
  align-items: center;
  transition: background-color 0.14s;

  &:hover {
    background: color-mix(in srgb, var(--el-text-color-primary) 5%, transparent);
  }

  &.is-fresh {
    background: color-mix(in srgb, var(--el-color-success) 10%, transparent);

    &:hover {
      background: color-mix(in srgb, var(--el-color-success) 15%, transparent);
    }
  }

  &.is-active {
    background: color-mix(in srgb, var(--el-text-color-primary) 8%, transparent);
  }

  &__hit {
    display: flex;
    min-width: 0;
    min-height: 64px;
    padding: 9px 14px;
    font: inherit;
    color: inherit;
    text-align: left;
    cursor: pointer;
    background: transparent;
    border: 0;
    border-radius: inherit;
    flex: 1;
    align-items: center;
    gap: 14px;

    &:focus-visible {
      outline: 2px solid var(--app-focus-color);
      outline-offset: -2px;
    }
  }

  &__lead {
    position: relative;
    display: flex;
    flex: none;

    i {
      position: absolute;
      right: -4px;
      bottom: -4px;
      width: 9px;
      height: 9px;
      background: var(--el-color-success);
      border: 2px solid var(--app-surface-color);
      border-radius: 50%;
      box-shadow: 0 0 8px var(--el-color-success);
    }
  }

  &__main {
    display: grid;
    min-width: 0;
    flex: 1;
    gap: 4px;

    strong {
      overflow: hidden;
      font-size: 14px;
      font-weight: 600;
      line-height: 20px;
      color: var(--el-text-color-primary);
      text-overflow: ellipsis;
      white-space: nowrap;
    }
  }

  &__sub {
    display: flex;
    min-width: 0;
    font-size: 13px;
    line-height: 20px;
    color: var(--el-text-color-secondary);
    align-items: center;
    gap: 8px;
  }

  &__note {
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  &.is-expanded &__sub {
    align-items: flex-start;
  }

  &.is-expanded &__note {
    overflow-wrap: anywhere;
    white-space: normal;
  }

  &__aside {
    display: flex;
    flex: none;
    flex-direction: column;
    align-items: flex-end;
    gap: 3px;

    time {
      font-size: 12px;
      font-variant-numeric: tabular-nums;
      line-height: 17px;
      color: var(--el-text-color-secondary);
    }
  }

  &__actions {
    display: flex;
    padding-right: 10px;
    margin-left: -6px;
    flex: none;
    align-items: center;
    gap: 2px;
  }
}

@media (width < 768px) {
  .now-row__hit {
    padding: 9px 10px;
    gap: 11px;
  }
}
</style>
