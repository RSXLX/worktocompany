import type { Plugin, ResolvedConfig } from 'vite'

import { existsSync, readdirSync, readFileSync } from 'fs'
import { createRequire } from 'module'
import { dirname, extname, join, resolve } from 'path'

// 应用图标子集：全部随应用打包，运行时不请求任何外部图标服务。
//
// 1. src/components/icon/alias.json 把历史图标名（ep:edit、fa:tasks …）指向 Lucide 图标，
//    页面代码与后台菜单里的旧名称无需改动，界面统一为同一套线性图标；
// 2. 源码中以字面量出现的 `prefix:name` 从 @iconify/json 取出（如 lucide:house 与品牌图标）；
// 3. 其余名称（如在菜单管理里新选的 Lucide 图标）由 src/plugins/svg-icon 按需加载对应图标集。

const VIRTUAL_ID = 'virtual:app-icons'
const RESOLVED_VIRTUAL_ID = '\0' + VIRTUAL_ID

const ICON_PREFIX = 'vi-' // 图标名前缀，与 icon.vue 的解析规则一致

const SCAN_EXTENSIONS = ['.vue', '.ts', '.tsx', '.js', '.jsx']

// 图标名称：prefix:name，二者均为小写字母、数字以 '-' 连接（Iconify 命名规则）
const NAME_PART = '[a-z0-9]+(?:-[a-z0-9]+)*'
const ICON_NAME_REG = new RegExp(`(?<![\\w-])(${NAME_PART}):(${NAME_PART})(?![\\w-])`, 'g')

const COLLECTION_PROPS = ['width', 'height', 'left', 'top'] // 子集保留的集合级属性

/** Lucide 默认线宽 2，按 16px 显示时偏粗，统一为 1.75（需与 src/plugins/svg-icon 一致） */
const thinStroke = (body: string) => body.replace(/stroke-width="2"/g, 'stroke-width="1.75"')

interface IconData {
  body: string
  [key: string]: unknown
}

interface IconifyCollection {
  prefix: string
  icons: Record<string, IconData>
  aliases?: Record<string, { parent: string } & Record<string, unknown>>
  [key: string]: unknown
}

/** 递归列出目录下需要扫描的文件 */
const listFiles = (dir: string, files: string[] = []): string[] => {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (entry.isSymbolicLink()) continue
    const file = join(dir, entry.name)
    if (entry.isDirectory()) {
      if (entry.name !== 'node_modules') {
        listFiles(file, files)
      }
    } else if (entry.isFile() && SCAN_EXTENSIONS.includes(extname(entry.name))) {
      files.push(file)
    }
  }
  return files
}

export const createAppIconsPlugin = (): Plugin => {
  const root = process.cwd()
  let config: ResolvedConfig | undefined
  let code: string | undefined

  const generate = (): string => {
    const require = createRequire(resolve(root, 'package.json'))
    const jsonDir = join(dirname(require.resolve('@iconify/json/package.json')), 'json')
    const available = new Set(
      readdirSync(jsonDir)
        .filter((name) => name.endsWith('.json'))
        .map((name) => name.slice(0, -'.json'.length))
    )
    const cache = new Map<string, IconifyCollection>()
    const load = (prefix: string) => {
      let data = cache.get(prefix)
      if (!data) {
        data = JSON.parse(readFileSync(join(jsonDir, `${prefix}.json`), 'utf-8'))
        cache.set(prefix, data as IconifyCollection)
      }
      return data as IconifyCollection
    }
    const has = (prefix: string, name: string) => {
      const { icons, aliases } = load(prefix)
      return Object.hasOwn(icons, name) || !!(aliases && Object.hasOwn(aliases, name))
    }

    const subsets = new Map<string, IconifyCollection>()
    const getSubset = (prefix: string) => {
      let subset = subsets.get(prefix)
      if (!subset) {
        subset = { prefix, icons: {} }
        const data = load(prefix)
        for (const key of COLLECTION_PROPS) {
          if (data[key] !== undefined) {
            subset[key] = data[key]
          }
        }
        subsets.set(prefix, subset)
      }
      return subset
    }
    const pick = (prefix: string, name: string) => {
      const data = load(prefix)
      const subset = getSubset(prefix)
      if (Object.hasOwn(subset.icons, name) || subset.aliases?.[name]) return
      if (Object.hasOwn(data.icons, name)) {
        const icon = data.icons[name]
        subset.icons[name] = prefix === 'lucide' ? { ...icon, body: thinStroke(icon.body) } : icon
        return
      }
      const alias = data.aliases?.[name]
      if (alias) {
        subset.aliases = subset.aliases || {}
        subset.aliases[name] = alias
        pick(prefix, alias.parent)
      }
    }

    // 1. 别名：把 Lucide 图形登记到历史名称下
    const lucide = load('lucide')
    const resolveLucide = (name: string): IconData | undefined =>
      lucide.icons[name] ||
      (lucide.aliases?.[name] ? resolveLucide(lucide.aliases[name].parent) : undefined)
    const aliasMap = JSON.parse(
      readFileSync(resolve(root, 'src/components/icon/alias.json'), 'utf-8')
    ) as Record<string, string>
    const invalid: string[] = []
    for (const [name, target] of Object.entries(aliasMap)) {
      const [prefix, iconName] = name.split(':')
      const icon = resolveLucide(target)
      if (!icon || !available.has(prefix)) {
        invalid.push(`${name} -> ${target}`)
        continue
      }
      getSubset(prefix).icons[iconName] = {
        body: thinStroke(icon.body),
        width: 24,
        height: 24,
        left: 0,
        top: 0
      }
    }
    if (invalid.length) {
      throw new Error(`[app-icons] alias.json 包含无效图标：\n  ${invalid.join('\n  ')}`)
    }

    // 2. 源码字面量：集合与图标都存在才收录，其它形如 a:b 的字符串忽略；已有别名的不重复收录
    const srcDir = resolve(root, 'src')
    for (const file of existsSync(srcDir) ? listFiles(srcDir) : []) {
      const content = readFileSync(file, 'utf-8')
      for (const match of content.matchAll(ICON_NAME_REG)) {
        const prefix =
          match[1].startsWith(ICON_PREFIX) && available.has(match[1].slice(ICON_PREFIX.length))
            ? match[1].slice(ICON_PREFIX.length)
            : match[1]
        if (!available.has(prefix) || aliasMap[`${prefix}:${match[2]}`]) continue
        if (has(prefix, match[2])) {
          pick(prefix, match[2])
        }
      }
    }

    const collections = [...subsets.values()].sort((a, b) => a.prefix.localeCompare(b.prefix))
    const count = collections.reduce((sum, item) => sum + Object.keys(item.icons).length, 0)
    config?.logger.info(`[app-icons] 已打包 ${count} 个图标（${collections.length} 个图标集）`)
    return `export const collections = ${JSON.stringify(collections)}\n`
  }

  return {
    name: 'app-icons',
    configResolved(resolvedConfig) {
      config = resolvedConfig
    },
    resolveId(id) {
      return id === VIRTUAL_ID ? RESOLVED_VIRTUAL_ID : undefined
    },
    load(id) {
      if (id !== RESOLVED_VIRTUAL_ID) return
      code ??= generate()
      return code
    }
  }
}
