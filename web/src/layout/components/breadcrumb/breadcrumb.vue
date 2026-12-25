<!-- 顶栏面包屑：标签页关闭时显示 -->
<script lang="ts" setup>
import { useNav } from '@/layout/components/nav'
import { useCrumbs } from '@/layout/components/page-header'

defineOptions({ name: 'Breadcrumb' })

const { openNode } = useNav()
const { title, parents } = useCrumbs()
</script>

<template>
  <ElBreadcrumb class="v-breadcrumb" separator="/">
    <ElBreadcrumbItem v-for="node in parents" :key="node.key">
      <a v-if="node.to" href="#" @click.prevent="openNode(node)">{{ node.title }}</a>
      <template v-else>{{ node.title }}</template>
    </ElBreadcrumbItem>
    <ElBreadcrumbItem>{{ title }}</ElBreadcrumbItem>
  </ElBreadcrumb>
</template>

<style lang="scss" scoped>
.v-breadcrumb {
  display: flex;
  overflow: hidden;
  font-size: 13px;
  white-space: nowrap;
}
</style>
