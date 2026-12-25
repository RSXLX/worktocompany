import type { BpmProcessInstanceSummary } from '@/api/bpm/process-instance'
import type { StatusTone } from '@/components/app-tag'
import type { IconTone } from '@/components/icon-tile'

import { createSharedComposable, useThrottleFn } from '@vueuse/core'
import dayjs from 'dayjs'

import {
  getHomeProcessInstancePage,
  getHomeTaskPage,
  getHomeTodoTaskPage,
  getHomeUnreadMessageList,
  getHomeWorkItemPage
} from '@/api/home'
import { updateNotifyMessageRead } from '@/api/system/notify/message'
import { QUICK_START_ENTRIES } from '@/config/quick-start'
import { useInbox } from '@/layout/components/nav/use-inbox'
import { useUserStore } from '@/store/modules/user'
import { BpmProcessInstanceStatus, OA_TASK_STATUS } from '@/utils/constants'
import { getDateRange } from '@/utils/date'
import { getDueInfo } from '@/utils/list-time'
import { checkPermi } from '@/utils/permission'

/** 待我审批、我负责的事、站内消息、我发起还在审批中的 */
export type NowKind = 'approval' | 'task' | 'message' | 'mine'

export interface NowItem {
  key: string
  kind: NowKind
  title: string
  note: string
  tag: { label: string; icon: string; tone: IconTone }
  user?: { name?: string; src?: string }
  icon?: string
  tone?: IconTone
  status: { label: string; tone: StatusTone }
  time?: Date | number // 审批、消息的发生时间
  dueTime?: Date | number // 事项的截止时间
  fresh?: boolean
  target: { id: number | string; taskId?: string; source?: 'task' | 'item' }
}

const PAGE_SIZE = 20
const TASK_AHEAD_DAYS = 14 // 只列两周内到期的事项
const REFRESH_THROTTLE = 5 * 1000

/** 流程编号形如「标识:版本:编号」，常用申请取自己的名称、图标与颜色 */
const getProcessTag = (definitionId?: string): NowItem['tag'] => {
  const key = definitionId?.split(':')[0]
  const entry = QUICK_START_ENTRIES.find((item) => item.key === key)
  return entry
    ? { label: entry.name, icon: entry.icon, tone: entry.tone }
    : { label: '审批', icon: 'lucide:stamp', tone: 'violet' }
}

/** 摘要的前两项 */
const joinSummary = (summary?: BpmProcessInstanceSummary[]) =>
  (summary ?? [])
    .filter((item) => item.value)
    .slice(0, 2)
    .map((item) => `${item.key} ${item.value}`)
    .join('，')

const getDueStatus = (dueTime: Date | number | undefined, doing: boolean): NowItem['status'] => {
  const { text, tone } = getDueInfo(dueTime)
  if (tone === 'overdue') {
    return { label: text, tone: 'danger' }
  }
  if (tone === 'soon') {
    return { label: `${text}到期`, tone: 'wait' }
  }
  return doing ? { label: '进行中', tone: 'run' } : { label: '未开始', tone: 'idle' }
}

/**
 * 「此刻」：需要当前用户处理的事，浮岛与工作台共用一份
 *
 * 各类各自加载、互不影响：某一类失败时保留上次的内容
 */
export const useNow = createSharedComposable(() => {
  const userStore = useUserStore()
  const inbox = useInbox()

  const lists = reactive<Record<NowKind, NowItem[]>>({
    approval: [],
    task: [],
    message: [],
    mine: []
  })
  const ready = ref(false)
  const failed = ref(false)

  const canTodo = () => checkPermi(['bpm:task:query'])
  const canProcess = () => checkPermi(['bpm:process-instance:query'])
  const canTask = () => checkPermi(['oa:task:query'])
  const canWorkItem = () => checkPermi(['pms:pm:work-item:query'])

  async function loadApprovals() {
    if (!canTodo()) {
      return
    }
    const { list } = await getHomeTodoTaskPage({ pageNo: 1, pageSize: PAGE_SIZE })
    lists.approval = list.map((item) => {
      const instance = item.processInstance
      return {
        key: `approval-${item.id}`,
        kind: 'approval',
        title: instance?.name ?? item.name,
        note: [instance?.startUser?.nickname, joinSummary(instance?.summary)]
          .filter(Boolean)
          .join(' · '),
        tag: getProcessTag(instance?.processDefinitionId),
        user: { name: instance?.startUser?.nickname, src: instance?.startUser?.avatar },
        status: { label: '待审批', tone: 'wait' },
        time: item.createTime,
        target: { id: item.processInstanceId, taskId: item.id }
      }
    })
  }

  async function loadMine() {
    if (!canProcess()) {
      return
    }
    const { list } = await getHomeProcessInstancePage({
      pageNo: 1,
      pageSize: PAGE_SIZE,
      status: BpmProcessInstanceStatus.RUNNING
    })
    const { nickname, avatar } = userStore.getUser
    lists.mine = list.map((item) => {
      const assignees = [
        ...new Set((item.tasks ?? []).map((task) => task.assigneeUser?.nickname).filter(Boolean))
      ]
      return {
        key: `mine-${item.id}`,
        kind: 'mine',
        title: item.name,
        note: assignees.length ? `等 ${assignees.join('、')} 审批` : joinSummary(item.summary),
        tag: getProcessTag(item.processDefinitionId),
        user: { name: nickname, src: avatar },
        status: { label: '审批中', tone: 'run' },
        time: item.startTime,
        target: { id: item.id }
      }
    })
  }

  /** 协同任务：接口不能按截止时间筛选，取未完成的再在这里排序 */
  async function loadOaTasks(): Promise<NowItem[]> {
    if (!canTask()) {
      return []
    }
    const pages = await Promise.all(
      [OA_TASK_STATUS.NEW, OA_TASK_STATUS.RECEIVED, OA_TASK_STATUS.IN_PROGRESS].map((status) =>
        getHomeTaskPage({ pageNo: 1, pageSize: 100, status, canceled: false })
      )
    )
    return pages
      .flatMap((page) => page.list)
      .map((item) => ({
        key: `task-${item.id}`,
        kind: 'task',
        title: item.title,
        note: item.publisherUserName ? `${item.publisherUserName} 分派` : '',
        tag: { label: '任务', icon: 'lucide:circle-check-big', tone: 'teal' },
        user: { name: item.publisherUserName },
        status: getDueStatus(item.endTime, item.receiverStatus === OA_TASK_STATUS.IN_PROGRESS),
        dueTime: item.endTime,
        target: { id: item.id, source: 'task' }
      }))
  }

  /** 我负责的项目事项 */
  async function loadWorkItems(): Promise<NowItem[]> {
    if (!canWorkItem()) {
      return []
    }
    const { list } = await getHomeWorkItemPage({
      pageNo: 1,
      pageSize: 50,
      endTime: getDateRange(dayjs().subtract(60, 'day'), dayjs().add(TASK_AHEAD_DAYS, 'day'))
    })
    return list.map((item) => ({
      key: `item-${item.id}`,
      kind: 'task',
      title: item.name,
      note: item.projectName,
      tag: { label: '项目', icon: 'lucide:folder-kanban', tone: 'blue' },
      icon: 'lucide:folder-kanban',
      tone: 'blue',
      status: getDueStatus(item.endTime, item.status === 2),
      dueTime: item.endTime,
      target: { id: item.id, source: 'item' }
    }))
  }

  async function loadTasks() {
    const rows = (await Promise.all([loadOaTasks(), loadWorkItems()])).flat()
    lists.task = rows
      .filter((item) => getDueInfo(item.dueTime).days <= TASK_AHEAD_DAYS)
      .sort((a, b) => Number(a.dueTime) - Number(b.dueTime))
  }

  async function loadMessages() {
    const list = (await getHomeUnreadMessageList()) ?? []
    lists.message = list.map((item) => ({
      key: `message-${item.id}`,
      kind: 'message',
      title: item.templateNickname,
      note: item.templateContent,
      tag: { label: '消息', icon: 'lucide:bell', tone: 'rust' },
      icon: 'lucide:bell',
      tone: 'rust',
      status: { label: '未读', tone: 'new' },
      time: item.createTime,
      fresh: true,
      target: { id: item.id }
    }))
  }

  let loading: Promise<void> | undefined
  /** 刷新全部；进行中的请求不重复发起 */
  function refresh() {
    loading ??= Promise.allSettled([loadApprovals(), loadMine(), loadTasks(), loadMessages()])
      .then((results) => {
        const allFailed = results.every((item) => item.status === 'rejected')
        ready.value ||= !allFailed
        failed.value = allFailed && !ready.value
        inbox.refresh()
      })
      .finally(() => (loading = undefined))
    return loading
  }

  const refreshLater = useThrottleFn(refresh, REFRESH_THROTTLE, true)

  /** 消息标为已读，留在列表里直到下次刷新，方便看完全文 */
  async function readMessage(item: NowItem) {
    if (!item.fresh) {
      return
    }
    await updateNotifyMessageRead([Number(item.target.id)])
    item.fresh = false
    item.status = { label: '已读', tone: 'idle' }
    inbox.refresh()
  }

  // 顶栏与侧栏的计数变化时，列表跟着更新
  watch([inbox.todoCount, inbox.messageCount], () => ready.value && refreshLater())

  return { lists, ready, failed, refresh, refreshLater, readMessage }
})
