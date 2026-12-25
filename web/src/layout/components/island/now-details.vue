<!-- 打开「此刻」里的一条：审批跳到详情页，任务与事项在弹窗里看 -->
<script lang="ts" setup>
import type { NowItem } from './use-now'

import { useLazyDialog } from '@/hooks/web/useLazyDialog'

const OaTaskDetail = defineAsyncComponent(
  () => import('@/views/oa/task/components/oa-task-detail.vue')
)
const WorkItemDetail = defineAsyncComponent(
  () => import('@/views/pms/pm/workitem/detail/components/work-item-detail.vue')
)

defineOptions({ name: 'NowDetails' })

const emit = defineEmits<{ success: [] }>()

const { push } = useRouter()

const taskDialog = useLazyDialog()
const workItemDialog = useLazyDialog()

function open({ kind, target }: NowItem) {
  if (kind === 'task') {
    target.source === 'task'
      ? taskDialog.open(target.id, 'received')
      : workItemDialog.open(target.id)
    return
  }
  push({
    name: 'BpmProcessInstanceDetail',
    query: { id: target.id, ...(target.taskId && { taskId: target.taskId }) }
  })
}

defineExpose({ open })
</script>

<template>
  <OaTaskDetail v-if="taskDialog.mounted" :ref="taskDialog.setRef" @success="emit('success')" />
  <WorkItemDetail
    v-if="workItemDialog.mounted"
    :ref="workItemDialog.setRef"
    @success="emit('success')"
  />
</template>
