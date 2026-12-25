<!-- 导航树：一级带图标，下级以竖线表示层级；只渲染已展开的部分 -->
<script lang="ts" setup>
import type { NavNode } from './types'

import { ElCollapseTransition } from 'element-plus'

import NavItem from './nav-item.vue'
import { useNav } from './use-nav'

defineOptions({ name: 'NavTree' })

withDefaults(
  defineProps<{
    nodes: NavNode[]
    level?: number
    showIcon?: boolean
  }>(),
  {
    level: 0,
    showIcon: true
  }
)

const { activeKey, activeTrail, expandedKeys, toggleNode } = useNav()

const isExpanded = (node: NavNode) => expandedKeys.value.has(node.key)

const isActive = (node: NavNode) =>
  node.children.length
    ? !isExpanded(node) && activeTrail.value.some((item) => item.key === node.key)
    : node.key === activeKey.value
</script>

<template>
  <ul :class="{ 'is-nested': level > 0, 'is-deep': level > 1 }" class="v-nav-tree">
    <li v-for="node in nodes" :key="node.key">
      <NavItem
        :active="isActive(node)"
        :expanded="isExpanded(node)"
        :node="node"
        :show-icon="showIcon && level === 0"
        @toggle="toggleNode(node, nodes)"
      />
      <ElCollapseTransition v-if="node.children.length">
        <div v-if="isExpanded(node)">
          <NavTree :level="level + 1" :nodes="node.children" />
        </div>
      </ElCollapseTransition>
    </li>
  </ul>
</template>

<style lang="scss" scoped>
.v-nav-tree {
  padding: 0;
  margin: 0;
  list-style: none;

  li + li {
    margin-top: 1px;
  }

  // 竖线与上级图标的中线对齐
  &.is-nested {
    padding: 0 0 0 8px;
    margin: 1px 0 4px 17px;
    border-left: 1px solid var(--layout-border-color);
  }

  &.is-deep {
    margin-left: 10px;
  }
}
</style>
