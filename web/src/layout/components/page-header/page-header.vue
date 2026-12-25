<!-- 统一页头：上级路径与页面标题 -->
<script lang="ts" setup>
import { hasPageHeader } from '@/config/page-header'
import { useNav } from '@/layout/components/nav'
import { useAppStore } from '@/store/modules/app'

import { useCrumbs } from './use-crumbs'

defineOptions({ name: 'PageHeader' })

const { t } = useI18n()
const appStore = useAppStore()
const { openNode } = useNav()
const { current, title, parents } = useCrumbs()

const visible = computed(
  () => appStore.getPageHeader && !!title.value && hasPageHeader(current.value.path)
)
</script>

<template>
  <header v-if="visible" class="v-page-header">
    <nav v-if="parents.length" :aria-label="t('layout.breadcrumb')" class="v-page-header__crumbs">
      <template v-for="node in parents" :key="node.key">
        <button v-if="node.to" type="button" @click="openNode(node)">{{ node.title }}</button>
        <span v-else>{{ node.title }}</span>
        <i aria-hidden="true">/</i>
      </template>
    </nav>
    <h1>{{ title }}</h1>
  </header>
</template>

<style lang="scss" scoped>
.v-page-header {
  margin-bottom: 18px;

  &__crumbs {
    display: flex;
    margin-bottom: 2px;
    font-size: 12px;
    line-height: 18px;
    color: var(--el-text-color-secondary);
    flex-wrap: wrap;
    gap: 6px;

    i {
      font-style: normal;
      color: var(--el-text-color-placeholder);
    }

    i:last-child {
      display: none;
    }

    button {
      padding: 0;
      font: inherit;
      color: inherit;
      cursor: pointer;
      background: transparent;
      border: 0;

      &:hover,
      &:focus-visible {
        color: var(--el-text-color-primary);
        text-decoration: underline;
        text-underline-offset: 3px;
        outline: none;
      }
    }
  }

  h1 {
    margin: 0;
    font-size: 24px;
    font-weight: 650;
    line-height: 32px;
    letter-spacing: -0.02em;
    color: var(--el-text-color-primary);
  }
}
</style>
