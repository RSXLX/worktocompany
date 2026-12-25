const REFRESH_INTERVAL = 60 * 1000 // 切回工作台时，距上次加载不足该时长则不重复请求

/**
 * 工作台卡片的加载状态：首次加载显示骨架，之后的刷新保留原内容；一张卡片失败不影响其它卡片
 *
 * @param load 加载数据，失败时抛出异常
 */
export function useHomeCard(load: () => Promise<void>) {
  const ready = ref(false) // 是否已有可显示的内容
  const loading = ref(false)
  const failed = ref(false)
  let loadedAt = 0

  async function refresh() {
    if (loading.value) {
      return
    }
    loading.value = true
    try {
      await load()
      ready.value = true
      failed.value = false
      loadedAt = Date.now()
    } catch {
      failed.value = !ready.value
    } finally {
      loading.value = false
    }
  }

  // 首次挂载时两个钩子都会触发，由 loading 与时间间隔去重
  onMounted(refresh)
  onActivated(() => {
    if (Date.now() - loadedAt > REFRESH_INTERVAL) {
      refresh()
    }
  })

  return { ready, loading, failed, refresh }
}
