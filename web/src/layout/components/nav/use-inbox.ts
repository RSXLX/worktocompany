import {
  createSharedComposable,
  useEventListener,
  useIntervalFn,
  useThrottleFn
} from '@vueuse/core'

import request from '@/config/axios'
import { useEmitt } from '@/hooks/web/useEmitt'
import router from '@/router'
import { useUserStore } from '@/store/modules/user'
import { checkPermi } from '@/utils/permission'

const REFRESH_INTERVAL = 2 * 60 * 1000 // 定时刷新间隔
const REFRESH_THROTTLE = 10 * 1000 // 切换页面、回到窗口时的最短刷新间隔

/** 待审批与未读消息的数量：侧栏、顶栏共用一份，静默请求，失败时保留上次结果 */
export const useInbox = createSharedComposable(() => {
  const userStore = useUserStore()

  const todoCount = ref(0)
  const messageCount = ref(0)

  async function loadTodoCount() {
    if (!checkPermi(['bpm:task:query'])) {
      todoCount.value = 0
      return
    }
    const page = await request.get<PageResult<any>>({
      url: '/bpm/task/todo-page',
      params: { pageNo: 1, pageSize: 1 },
      silent: true
    })
    todoCount.value = page?.total ?? 0
  }

  async function loadMessageCount() {
    const count = await request.get<number>({
      url: '/system/notify-message/get-unread-count',
      silent: true
    })
    messageCount.value = count ?? 0
  }

  /** 刷新数量；未登录时清零 */
  async function refresh() {
    if (!userStore.getIsSetUser) {
      todoCount.value = 0
      messageCount.value = 0
      return
    }
    await Promise.allSettled([loadTodoCount(), loadMessageCount()])
  }

  const refreshLater = useThrottleFn(refresh, REFRESH_THROTTLE, true)

  watch(() => router.currentRoute.value.path, refreshLater)
  useEventListener(window, 'focus', refreshLater)
  useIntervalFn(() => {
    if (!document.hidden) {
      refresh()
    }
  }, REFRESH_INTERVAL)
  useEmitt({ name: 'tenant:change', callback: refresh })
  refresh()

  return { todoCount, messageCount, refresh }
})
