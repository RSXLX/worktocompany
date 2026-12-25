import type { RouteMeta } from 'vue-router'
import type { NavNode } from './types'

import { isHttpUrl } from '@/utils'
import { createRouteLocation, resolveDynamicPath } from '@/utils/route-params'
import { getRouteTitle } from '@/utils/route-title'
import { pathResolve } from '@/utils/router-helper'

const resolvePath = (path: string, meta?: RouteMeta) =>
  isHttpUrl(path) ? path : resolveDynamicPath(path, meta?.params)

const buildPage = (path: string, route: AppRouteRecordRaw, parentMeta: RouteMeta = {}): NavNode => {
  const meta = route.meta ?? {}
  // 子页面没有标题时，标题与来源标记一起取父级，后端菜单原文不会被当作语言 key 翻译
  const titleMeta = meta.title === undefined ? parentMeta : meta
  return {
    key: resolvePath(path, meta.params ? meta : parentMeta),
    title: getRouteTitle(titleMeta),
    icon: meta.icon || parentMeta.icon,
    children: [],
    ...(meta.link || isHttpUrl(path)
      ? { link: meta.link || path }
      : { to: createRouteLocation(path, meta, route.name) })
  }
}

/**
 * 菜单路由转导航节点；隐藏的菜单、没有可见子页面的空目录返回 undefined。
 * 目录下只有一个可见页面、且没有设置「总是显示」时，收为一项
 */
export const buildNavNode = (route: AppRouteRecordRaw, parentPath = '/'): NavNode | undefined => {
  const meta = route.meta ?? {}
  if (meta.hidden) {
    return undefined
  }
  const fullPath = isHttpUrl(route.path) ? route.path : pathResolve(parentPath, route.path)
  const children = (route.children ?? []).filter((child) => !child.meta?.hidden)
  if (!children.length) {
    return meta.alwaysShow ? undefined : buildPage(fullPath, route)
  }
  if (children.length === 1 && !children[0].children?.length && !meta.alwaysShow) {
    return buildPage(pathResolve(fullPath, children[0].path), children[0], meta)
  }
  const nodes = children
    .map((child) => buildNavNode(child, resolvePath(fullPath, meta)))
    .filter((node): node is NavNode => !!node)
  if (!nodes.length) {
    return undefined
  }
  return {
    key: resolvePath(fullPath, meta),
    title: getRouteTitle(meta),
    icon: meta.icon,
    children: nodes
  }
}

/** 从根到目标节点的路径；没有找到返回空数组 */
export const findNavTrail = (nodes: NavNode[], key: string): NavNode[] => {
  for (const node of nodes) {
    if (!node.children.length) {
      if (node.key === key) {
        return [node]
      }
      continue
    }
    const trail = findNavTrail(node.children, key)
    if (trail.length) {
      return [node, ...trail]
    }
  }
  return []
}

/** 目录下的第一个站内页面 */
export const findFirstPage = (node: NavNode): NavNode | undefined => {
  if (!node.children.length) {
    return node.to ? node : undefined
  }
  for (const child of node.children) {
    const page = findFirstPage(child)
    if (page) {
      return page
    }
  }
}
