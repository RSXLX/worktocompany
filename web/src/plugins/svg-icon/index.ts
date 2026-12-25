import type { IconifyJSON } from '@iconify/vue'

import 'virtual:svg-icons-register'

import { shallowRef } from 'vue'
import { addCollection, iconLoaded } from '@iconify/vue'
import { collections } from 'virtual:app-icons'

// 源码用到的图标与历史名称别名（build/vite/appIcons.ts），首次渲染前同步注册
const registerBundled = () => collections.forEach((collection) => addCollection(collection))
registerBundled()

/** Lucide 默认线宽 2，按 16px 显示时偏粗，统一为 1.75（与 build/vite/appIcons.ts 一致） */
const thinStroke = (collection: IconifyJSON): IconifyJSON => ({
  ...collection,
  icons: Object.fromEntries(
    Object.entries(collection.icons).map(([name, icon]) => [
      name,
      { ...icon, body: icon.body.replace(/stroke-width="2"/g, 'stroke-width="1.75"') }
    ])
  )
})

// 未打包的图标（如在菜单管理里新选的图标）按图标集整体加载，仍来自本应用，不请求外部服务
const COLLECTION_LOADERS: Record<string, () => Promise<IconifyJSON>> = {
  lucide: async () => thinStroke((await import('@iconify/json/json/lucide.json')).default as any),
  ep: async () => (await import('@iconify/json/json/ep.json')).default as any,
  fa: async () => (await import('@iconify/json/json/fa.json')).default as any,
  'fa-solid': async () => (await import('@iconify/json/json/fa-solid.json')).default as any
}

const loadedVersion = shallowRef(0) // 图标集加载完成后递增，触发使用处重新判断
const loadingTasks = new Map<string, Promise<IconifyJSON | undefined>>()

/** 加载完整图标集；不支持的前缀返回 undefined */
export const loadIconCollection = (prefix: string): Promise<IconifyJSON | undefined> => {
  let task = loadingTasks.get(prefix)
  if (!task) {
    task = Object.hasOwn(COLLECTION_LOADERS, prefix)
      ? COLLECTION_LOADERS[prefix]().then((collection) => {
          addCollection(collection)
          registerBundled() // 别名优先于图标集原图形
          loadedVersion.value++
          return collection
        })
      : Promise.resolve(undefined)
    task.catch(() => loadingTasks.delete(prefix)) // 加载失败时允许重试
    loadingTasks.set(prefix, task)
  }
  return task
}

/** 图标数据是否已注册（含别名）；在渲染函数中调用时随图标集加载更新 */
export const isIconAvailable = (name?: string) => {
  void loadedVersion.value
  return !!name && iconLoaded(name)
}

const warnedIcons = new Set<string>()

/** 图标未注册时加载所属图标集；仍没有时开发环境提示一次 */
export const ensureIcon = async (name?: string) => {
  if (!name || iconLoaded(name)) {
    return
  }
  await loadIconCollection(name.split(':')[0]).catch(() => undefined)
  if (import.meta.env.DEV && !iconLoaded(name) && !warnedIcons.has(name)) {
    warnedIcons.add(name)
    console.warn(`[Icon] 找不到图标 "${name}"：请改用 lucide: 图标，或在 alias.json 中登记别名`)
  }
}
