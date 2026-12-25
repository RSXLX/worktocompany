<!-- 审批详情的右侧：审批流 -->
<script lang="ts" setup>
import type {
  BpmApprovalDetailActivityNode,
  BpmApprovalDetailActivityNodeTask
} from '@/api/bpm/process-instance'
import type { UserSimpleRespVO } from '@/api/system/user'

import { ArrowDown, Check, Clock, Close, Delete, Loading, Minus } from '@element-plus/icons-vue'

import auditorSvg from '@/assets/bpm/auditor.svg'
import childProcessSvg from '@/assets/bpm/child-process.svg'
import conditionSvg from '@/assets/bpm/condition.svg'
import copySvg from '@/assets/bpm/copy.svg'
import finishSvg from '@/assets/bpm/finish.svg'
import parallelSvg from '@/assets/bpm/parallel.svg'
import starterSvg from '@/assets/bpm/starter.svg'
import transactorSvg from '@/assets/bpm/transactor.svg'
import { BpmTaskStatusEnum, BpmCandidateStrategyEnum, BpmNodeTypeEnum } from '@/utils/constants'
import { formatDateTime } from '@/utils/date'
import { isEmpty } from '@/utils'
import { TaskEvidenceCell } from '@/views/bpm/task/components'
import { UserSelectModal } from '@/views/system/user/components'

defineOptions({ name: 'BpmProcessInstanceTimeline' })
const props = withDefaults(
  defineProps<{
    activityNodes: BpmApprovalDetailActivityNode[] // 审批节点信息
    showStatusIcon?: boolean // 是否显示头像右下角状态图标
    enableApproveUserSelect?: boolean // 是否开启审批人自选功能
  }>(),
  {
    showStatusIcon: true,
    enableApproveUserSelect: false
  }
)
const emit = defineEmits<{
  selectUserConfirm: [id: any, userList: any[]]
}>()

const { push } = useRouter()

const statusIconMap2 = {
  // 跳过
  '-2': { color: 'var(--el-border-color-darker)', icon: 'ep:arrow-down' },
  // 未开始
  '-1': { color: 'var(--el-text-color-placeholder)', icon: 'ep-clock' },
  // 待审批
  '0': { color: 'var(--app-chart-3)', icon: 'ep:loading' },
  // 审批中
  '1': { color: 'var(--app-chart-1)', icon: 'ep:loading' },
  // 审批通过
  '2': { color: 'var(--app-chart-3)', icon: 'ep:circle-check-filled' },
  // 审批不通过
  '3': { color: 'var(--app-danger-solid)', icon: 'fa-solid:times-circle' },
  // 取消
  '4': { color: 'var(--el-border-color-darker)', icon: 'ep:delete-filled' },
  // 退回
  '5': { color: 'var(--app-danger-solid)', icon: 'ep:remove-filled' },
  // 委派中
  '6': { color: 'var(--app-chart-1)', icon: 'ep:loading' },
  // 审批通过中
  '7': { color: 'var(--app-chart-3)', icon: 'ep:circle-check-filled' },
  // 已退回，等待退回目标处理人修改
  '8': { color: 'var(--app-danger-solid)', icon: 'ep:remove-filled' }
} // 审批任务状态的头像角标图标

const statusIconMap = {
  // 跳过
  '-2': { color: 'var(--el-text-color-placeholder)', icon: ArrowDown },
  // 审批未开始
  '-1': { color: 'var(--el-text-color-placeholder)', icon: Clock },
  '0': { color: 'var(--app-chart-3)', icon: Clock },
  // 审批中
  '1': { color: 'var(--app-chart-1)', icon: Loading },
  // 审批通过
  '2': { color: 'var(--app-chart-3)', icon: Check },
  // 审批不通过
  '3': { color: 'var(--app-danger-solid)', icon: Close },
  // 已取消
  '4': { color: 'var(--el-border-color-darker)', icon: Delete },
  // 退回
  '5': { color: 'var(--app-danger-solid)', icon: Minus },
  // 委派中
  '6': { color: 'var(--app-chart-1)', icon: Loading },
  // 审批通过中
  '7': { color: 'var(--app-chart-3)', icon: Check },
  // 已退回，等待退回目标处理人修改
  '8': { color: 'var(--app-danger-solid)', icon: Loading }
} // 审批节点状态的时间线图标

const nodeTypeSvgMap = {
  // 结束节点
  [BpmNodeTypeEnum.END_EVENT_NODE]: { color: 'var(--el-text-color-placeholder)', svg: finishSvg },
  // 发起人节点
  [BpmNodeTypeEnum.START_USER_NODE]: { color: 'var(--el-text-color-placeholder)', svg: starterSvg },
  // 审批人节点
  [BpmNodeTypeEnum.USER_TASK_NODE]: { color: 'var(--app-chart-2)', svg: auditorSvg },
  // 办理人节点
  [BpmNodeTypeEnum.TRANSACTOR_NODE]: { color: 'var(--app-chart-2)', svg: transactorSvg },
  // 抄送人节点
  [BpmNodeTypeEnum.COPY_TASK_NODE]: { color: 'var(--app-chart-1)', svg: copySvg },
  // 条件分支节点
  [BpmNodeTypeEnum.CONDITION_NODE]: { color: 'var(--app-chart-3)', svg: conditionSvg },
  // 并行分支节点
  [BpmNodeTypeEnum.PARALLEL_BRANCH_NODE]: { color: 'var(--app-chart-3)', svg: parallelSvg },
  // 子流程节点
  [BpmNodeTypeEnum.CHILD_PROCESS_NODE]: { color: 'var(--app-chart-3)', svg: childProcessSvg }
}

const onlyStatusIconShow = [
  BpmTaskStatusEnum.NOT_START,
  BpmTaskStatusEnum.WAIT,
  BpmTaskStatusEnum.RUNNING,
  BpmTaskStatusEnum.WAIT_REVISION
] // 只有状态是 -1、0、1、8 才展示头像右下角的状态图标

const customApproveUsers: any = ref({}) // key：activityId，value：用户列表
const userSelectModalRef = ref<InstanceType<typeof UserSelectModal>>()
const selectedActivityNodeId = ref<string>() // 正在选择审批人的节点编号

/** 获得时间线上的节点图标 */
function getApprovalNodeImg(nodeType: BpmNodeTypeEnum) {
  return nodeTypeSvgMap[nodeType]?.svg
}

/** 获得节点状态图标 */
function getApprovalNodeIcon(taskStatus: number, nodeType: BpmNodeTypeEnum) {
  if (taskStatus == BpmTaskStatusEnum.NOT_START) {
    return statusIconMap[taskStatus]?.icon
  }

  if (
    nodeType === BpmNodeTypeEnum.START_USER_NODE ||
    nodeType === BpmNodeTypeEnum.USER_TASK_NODE ||
    nodeType === BpmNodeTypeEnum.TRANSACTOR_NODE ||
    nodeType === BpmNodeTypeEnum.CHILD_PROCESS_NODE ||
    nodeType === BpmNodeTypeEnum.END_EVENT_NODE
  ) {
    return statusIconMap[taskStatus]?.icon
  }
}

/** 获得节点状态颜色 */
function getApprovalNodeColor(taskStatus: number) {
  return statusIconMap[taskStatus]?.color
}

/** 获得节点展示的时间 */
function getApprovalNodeTime(node: BpmApprovalDetailActivityNode) {
  if (node.nodeType === BpmNodeTypeEnum.START_USER_NODE && node.startTime) {
    return `${formatDateTime(node.startTime)}`
  }
  if (node.endTime) {
    return `${formatDateTime(node.endTime)}`
  }
  if (node.startTime) {
    return `${formatDateTime(node.startTime)}`
  }
}

/** 是否展示审批意见、附件和签名 */
function shouldShowTaskEvidence(
  task: BpmApprovalDetailActivityNodeTask,
  nodeType: BpmNodeTypeEnum,
  nodeIndex: number
) {
  // 第一个发起人节点系统自动通过的，不展示审批意见
  if (nodeType === BpmNodeTypeEnum.START_USER_NODE && nodeIndex === 0) {
    return false
  }
  return (
    Boolean(
      task.status === BpmTaskStatusEnum.WAIT_REVISION ||
      task.reason ||
      task.attachments?.length ||
      task.signPicUrl
    ) &&
    [
      BpmNodeTypeEnum.START_USER_NODE,
      BpmNodeTypeEnum.USER_TASK_NODE,
      BpmNodeTypeEnum.TRANSACTOR_NODE
    ].includes(nodeType)
  )
}

/** 获取任务留痕意见标题 */
function getTaskEvidenceReasonLabel(nodeType: BpmNodeTypeEnum) {
  return nodeType === BpmNodeTypeEnum.TRANSACTOR_NODE ? '办理意见' : '审批意见'
}

/** 选择自定义审批人 */
function handleSelectUser(activityId: string, selectedList: any[]) {
  selectedActivityNodeId.value = activityId
  userSelectModalRef.value!.open(selectedList.map((item) => item.id))
}

/** 确认选择的自定义审批人 */
function handleUserSelectConfirm(userList: UserSimpleRespVO[]) {
  const activityId = selectedActivityNodeId.value
  if (!activityId) {
    return
  }
  customApproveUsers.value[activityId] = userList
  emit('selectUserConfirm', activityId, userList)
}

/** 跳转子流程 */
function handleChildProcess(activity: any) {
  if (!activity.processInstanceId) {
    return
  }
  push({
    name: 'BpmProcessInstanceDetail',
    query: {
      id: activity.processInstanceId
    }
  })
}

/** 设置自定义审批人 */
function setCustomApproveUsers(activityId: string, users: any[]) {
  customApproveUsers.value[activityId] = users || []
}

/** 批量设置多个节点的自定义审批人 */
function batchSetCustomApproveUsers(data: Record<string, any[]>) {
  Object.keys(data).forEach((activityId) => {
    customApproveUsers.value[activityId] = data[activityId] || []
  })
}

defineExpose({ setCustomApproveUsers, batchSetCustomApproveUsers })
</script>

<template>
  <ElTimeline class="pt-20px">
    <!-- 遍历每个审批节点 -->
    <ElTimelineItem
      v-for="(activity, index) in activityNodes"
      :key="index"
      size="large"
      :icon="getApprovalNodeIcon(activity.status, activity.nodeType)"
      :color="getApprovalNodeColor(activity.status)"
    >
      <template #dot>
        <div
          class="position-absolute left--10px top--6px rounded-9px w-30px h-30px flex justify-center items-center bg-[var(--el-fill-color-darker)] p-7px"
        >
          <img class="w-full h-full" :src="getApprovalNodeImg(activity.nodeType)" alt="" />
          <div
            v-if="props.showStatusIcon"
            class="position-absolute top-17px left-17px rounded-full flex items-center p-1px border-2 border-[var(--app-surface-color)] border-solid"
            :style="{ backgroundColor: getApprovalNodeColor(activity.status) }"
          >
            <ElIcon :size="11" color="#fff">
              <component :is="getApprovalNodeIcon(activity.status, activity.nodeType)" />
            </ElIcon>
          </div>
        </div>
      </template>
      <div class="flex flex-col items-start gap2" :id="`activity-task-${activity.id}-${index}`">
        <!-- 第一行：节点名称、时间 -->
        <div class="flex w-full">
          <div class="font-bold">
            {{ activity.name }}
            <span v-if="activity.status === BpmTaskStatusEnum.SKIP">【跳过】</span>
          </div>
          <!-- 信息：时间 -->
          <div
            v-if="activity.status !== BpmTaskStatusEnum.NOT_START"
            class="text-[var(--el-text-color-secondary)] text-13px mt-1 ml-auto"
          >
            {{ getApprovalNodeTime(activity) }}
          </div>
        </div>
        <div v-if="activity.nodeType === BpmNodeTypeEnum.CHILD_PROCESS_NODE">
          <ElButton
            type="primary"
            plain
            size="small"
            @click="handleChildProcess(activity)"
            :disabled="!activity.processInstanceId"
          >
            查看子流程
          </ElButton>
        </div>
        <!-- 需要自定义选择审批人 -->
        <div
          class="flex flex-wrap gap2 items-center"
          v-if="
            isEmpty(activity.tasks) &&
            ((BpmCandidateStrategyEnum.START_USER_SELECT === activity.candidateStrategy &&
              isEmpty(activity.candidateUsers)) ||
              (props.enableApproveUserSelect &&
                BpmCandidateStrategyEnum.APPROVE_USER_SELECT === activity.candidateStrategy))
          "
        >
          <!--  && activity.nodeType === BpmNodeTypeEnum.USER_TASK_NODE -->
          <ElTooltip content="添加用户" placement="left">
            <ElButton
              class="!px-6px"
              @click="handleSelectUser(activity.id, customApproveUsers[activity.id])"
            >
              <img
                class="w-18px text-[var(--el-text-color-placeholder)]"
                src="@/assets/bpm/add-user.svg"
                alt=""
              />
            </ElButton>
          </ElTooltip>
          <div
            v-for="(user, idx1) in customApproveUsers[activity.id]"
            :key="idx1"
            class="position-relative h-34px flex items-center gap-7px rounded-10px bg-[var(--el-fill-color-light)] pl-5px pr-11px"
          >
            <UserAvatar :name="user.nickname" :size="24" :src="user.avatar" />
            {{ user.nickname }}
          </div>
        </div>
        <div v-else class="flex items-center flex-wrap mt-1 gap2">
          <!-- 情况一：遍历每个审批节点下的【进行中】task 任务 -->
          <div v-for="(task, idx) in activity.tasks" :key="idx" class="flex flex-col pr-2 gap2">
            <div
              class="position-relative flex flex-wrap gap2"
              v-if="task.assigneeUser || task.ownerUser"
            >
              <!-- 信息：头像昵称 -->
              <div
                class="position-relative h-34px flex items-center gap-7px rounded-10px bg-[var(--el-fill-color-light)] pl-5px pr-11px"
              >
                <template v-if="task.assigneeUser?.avatar || task.assigneeUser?.nickname">
                  <UserAvatar
                    :name="task.assigneeUser?.nickname"
                    :size="24"
                    :src="task.assigneeUser?.avatar"
                  />
                  {{ task.assigneeUser?.nickname }}
                </template>
                <template v-else-if="task.ownerUser?.avatar || task.ownerUser?.nickname">
                  <UserAvatar
                    :name="task.ownerUser?.nickname"
                    :size="24"
                    :src="task.ownerUser?.avatar"
                  />
                  {{ task.ownerUser?.nickname }}
                </template>
                <!-- 信息：任务 ICON -->
                <div
                  v-if="props.showStatusIcon && onlyStatusIconShow.includes(task.status)"
                  class="position-absolute top-18px left-19px rounded-full flex items-center p-1px border-2 border-[var(--app-surface-color)] border-solid"
                  :style="{ backgroundColor: statusIconMap2[task.status]?.color }"
                >
                  <Icon :size="11" :icon="statusIconMap2[task.status]?.icon" color="#FFFFFF" />
                </div>
              </div>
            </div>
            <teleport defer :to="`#activity-task-${activity.id}-${index}`">
              <div
                v-if="shouldShowTaskEvidence(task, activity.nodeType, index)"
                class="text-[var(--el-text-color-secondary)] text-13px mt-1 w-full bg-[var(--el-fill-color-light)] p2 rounded-md"
              >
                <div
                  v-if="task.status === BpmTaskStatusEnum.WAIT_REVISION"
                  class="mb-1 text-orange-600"
                >
                  已退回至 【{{ task.revisionTargetNodeName || '目标' }}】 节点
                  <span v-if="task.revisionAssigneeUser?.nickname"
                    >，等待 {{ task.revisionAssigneeUser.nickname }} 修改</span
                  >
                  <span v-else>，等待目标处理人修改</span>
                </div>
                <div v-if="task.reason">
                  {{
                    task.status === BpmTaskStatusEnum.WAIT_REVISION
                      ? '退回原因'
                      : getTaskEvidenceReasonLabel(activity.nodeType)
                  }}：{{ task.reason }}
                </div>
                <TaskEvidenceCell
                  v-if="task.attachments?.length || task.signPicUrl"
                  class="mt-2 !justify-start"
                  :attachments="task.attachments"
                  :sign-pic-url="task.signPicUrl"
                />
              </div>
            </teleport>
          </div>
          <!-- 情况二：遍历每个审批节点下的【候选的】task 任务。例如说，1）依次审批，2）未来的审批任务等 -->
          <div
            v-for="(user, idx1) in activity.candidateUsers"
            :key="idx1"
            class="position-relative h-34px flex items-center gap-7px rounded-10px bg-[var(--el-fill-color-light)] pl-5px pr-11px"
          >
            <UserAvatar :name="user.nickname" :size="24" :src="user.avatar" />
            {{ user.nickname }}

            <!-- 信息：任务 ICON -->
            <div
              v-if="props.showStatusIcon"
              class="position-absolute top-18px left-19px rounded-full flex items-center p-1px border-2 border-[var(--app-surface-color)] border-solid"
              :style="{ backgroundColor: statusIconMap2['-1']?.color }"
            >
              <Icon :size="11" :icon="statusIconMap2['-1']?.icon" color="#FFFFFF" />
            </div>
          </div>
        </div>
      </div>
    </ElTimelineItem>
  </ElTimeline>

  <!-- 用户选择弹窗 -->
  <UserSelectModal ref="userSelectModalRef" @confirm="handleUserSelectConfirm" />
</template>
