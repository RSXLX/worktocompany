import type { IconTone } from '@/components/icon-tile'

/** 工作台「发起申请」里的业务申请：进入对应列表页并直接打开新建表单 */
export interface QuickStartEntry {
  key: string // 流程标识，用于和流程列表去重
  name: string
  icon: string
  tone: IconTone
  route: string // 列表页的路由名称，没有该菜单时不显示
  permission: string
}

/** 按使用频率排列，前 8 个直接显示 */
export const QUICK_START_ENTRIES: QuickStartEntry[] = [
  {
    key: 'oa_leave_apply',
    name: '请假',
    icon: 'lucide:tree-palm',
    tone: 'teal',
    route: 'OaLeaveApply',
    permission: 'oa:leave-apply:create'
  },
  {
    key: 'oa_reimbursement',
    name: '费用报销',
    icon: 'lucide:receipt-text',
    tone: 'ochre',
    route: 'OaReimbursement',
    permission: 'oa:reimbursement:create'
  },
  {
    key: 'oa_travel_apply',
    name: '出差',
    icon: 'lucide:plane',
    tone: 'blue',
    route: 'OaTravelApply',
    permission: 'oa:travel-apply:save'
  },
  {
    key: 'oa_overtime_apply',
    name: '加班',
    icon: 'lucide:clock',
    tone: 'violet',
    route: 'OaOvertimeApply',
    permission: 'oa:overtime-apply:create'
  },
  {
    key: 'oa_meeting_room_booking',
    name: '订会议室',
    icon: 'lucide:presentation',
    tone: 'blue',
    route: 'OaMeetingRoomBooking',
    permission: 'oa:meeting-room-booking:create'
  },
  {
    key: 'oa_supply_apply',
    name: '领用物品',
    icon: 'lucide:package-open',
    tone: 'rust',
    route: 'OaSupplyApply',
    permission: 'oa:supply-apply:create'
  },
  {
    key: 'oa_seal_apply',
    name: '用印',
    icon: 'lucide:stamp',
    tone: 'plum',
    route: 'OaSealApply',
    permission: 'oa:seal-apply:create'
  },
  {
    key: 'oa_vehicle_apply',
    name: '用车',
    icon: 'lucide:car',
    tone: 'teal',
    route: 'OaVehicleApply',
    permission: 'oa:vehicle-apply:create'
  },
  {
    key: 'oa_travel_reimbursement',
    name: '差旅报销',
    icon: 'lucide:tickets',
    tone: 'ochre',
    route: 'OaTravelReimbursement',
    permission: 'oa:travel-reimbursement:save'
  },
  {
    key: 'oa_regular_apply',
    name: '转正',
    icon: 'lucide:user-check',
    tone: 'teal',
    route: 'OaRegularApply',
    permission: 'oa:regular-apply:create'
  },
  {
    key: 'oa_vehicle_return',
    name: '还车',
    icon: 'lucide:square-parking',
    tone: 'neutral',
    route: 'OaVehicleReturn',
    permission: 'oa:vehicle-return:create'
  },
  {
    key: 'oa_official_doc_send',
    name: '公文发文',
    icon: 'lucide:file-output',
    tone: 'violet',
    route: 'OaOfficialDocSend',
    permission: 'oa:officialdoc-send:create'
  },
  {
    key: 'oa_official_doc_receive',
    name: '公文收文',
    icon: 'lucide:file-input',
    tone: 'violet',
    route: 'OaOfficialDocReceive',
    permission: 'oa:officialdoc-receive:create'
  },
  {
    key: 'oa_resign_apply',
    name: '离职',
    icon: 'lucide:log-out',
    tone: 'neutral',
    route: 'OaResignApply',
    permission: 'oa:resign-apply:create'
  }
]
