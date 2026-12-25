import type { BpmCategoryRespVO } from '@/api/bpm/category'
import type { BpmProcessDefinitionRespVO } from '@/api/bpm/definition'
import type {
  BpmProcessInstanceCopyRespVO,
  BpmProcessInstancePageReqVO,
  BpmProcessInstanceRespVO
} from '@/api/bpm/process-instance'
import type { BpmTaskPageReqVO, BpmTaskRespVO } from '@/api/bpm/task'
import type { HrmHrHomeStatisticsRespVO } from '@/api/hrm/home'
import type { OaAnnouncementPageReqVO, OaAnnouncementRespVO } from '@/api/oa/announcement'
import type {
  OaAttendancePageReqVO,
  OaAttendanceRespVO,
  OaAttendanceWeekReportRespVO
} from '@/api/oa/attendance'
import type { OaLeaveApplyPageReqVO, OaLeaveApplyRespVO } from '@/api/oa/leave'
import type {
  OaMeetingRoomBookingPageReqVO,
  OaMeetingRoomBookingRespVO
} from '@/api/oa/meetingroom/booking'
import type { OaSchedulePageReqVO, OaScheduleRespVO } from '@/api/oa/schedule'
import type { OaTaskPageReqVO, OaTaskRespVO } from '@/api/oa/task'
import type { OaWorkReportPageReqVO, OaWorkReportRespVO } from '@/api/oa/workreport'
import type { PmsKnowledgeRecentListRespVO } from '@/api/pms/kb/interaction/view-record'
import type { PmsWorkbenchPageReqVO, PmsWorkbenchWorkItemRespVO } from '@/api/pms/pm/workbench'
import type { NoticePageReqVO, NoticeRespVO } from '@/api/system/notice'
import type { NotifyMessageRespVO } from '@/api/system/notify/message'
import type { UserProfileRespVO } from '@/api/system/user/profile'

import request from '@/config/axios'

/**
 * 工作台的查询接口
 *
 * 与各业务模块用的是同一批接口，区别是失败时不弹提示：卡片各自显示「加载失败」与重试，互不影响
 */
const get = <T>(url: string, params?: object) => request.get<T>({ url, params, silent: true })

/** 当前用户的部门、岗位 */
export const getHomeProfile = () => get<UserProfileRespVO>('/system/user/profile/get')

/** 待我审批 */
export const getHomeTodoTaskPage = (params: BpmTaskPageReqVO) =>
  get<PageResult<BpmTaskRespVO>>('/bpm/task/todo-page', params)

/** 退回给我修改 */
export const getHomeRevisionTaskPage = (params: BpmTaskPageReqVO) =>
  get<PageResult<BpmTaskRespVO>>('/bpm/task/revision-page', params)

/** 我已处理 */
export const getHomeDoneTaskPage = (params: BpmTaskPageReqVO) =>
  get<PageResult<BpmTaskRespVO>>('/bpm/task/done-page', params)

/** 我发起的 */
export const getHomeProcessInstancePage = (params: BpmProcessInstancePageReqVO) =>
  get<PageResult<BpmProcessInstanceRespVO>>('/bpm/process-instance/my-page', params)

/** 抄送我的 */
export const getHomeCopyPage = (params: PageParam) =>
  get<PageResult<BpmProcessInstanceCopyRespVO>>('/bpm/process-instance/copy/page', params)

/** 可发起的流程 */
export const getHomeProcessDefinitionList = () =>
  get<BpmProcessDefinitionRespVO[]>('/bpm/process-definition/list', { suspensionState: 1 })

/** 流程分类 */
export const getHomeCategoryList = () => get<BpmCategoryRespVO[]>('/bpm/category/simple-list')

/** 今日考勤 */
export const getHomeTodayAttendanceList = () =>
  get<OaAttendanceRespVO[]>('/oa/attendance/my-today-list')

/** 我的考勤记录 */
export const getHomeAttendancePage = (params: OaAttendancePageReqVO) =>
  get<PageResult<OaAttendanceRespVO>>('/oa/attendance/my-page', params)

/** 下属本周考勤 */
export const getHomeTeamAttendance = (startDate: string) =>
  get<OaAttendanceWeekReportRespVO[]>('/oa/attendance/week-report', { startDate })

/** 日程 */
export const getHomeSchedulePage = (params: OaSchedulePageReqVO) =>
  get<PageResult<OaScheduleRespVO>>('/oa/schedule/page', params)

/** 我预定的会议室 */
export const getHomeMeetingPage = (params: OaMeetingRoomBookingPageReqVO) =>
  get<PageResult<OaMeetingRoomBookingRespVO>>('/oa/meeting-room-booking/page', params)

/** 分派给我的任务 */
export const getHomeTaskPage = (params: OaTaskPageReqVO) =>
  get<PageResult<OaTaskRespVO>>('/oa/task/received-page', params)

/** 我负责的项目事项 */
export const getHomeWorkItemPage = (params: PmsWorkbenchPageReqVO) =>
  get<PageResult<PmsWorkbenchWorkItemRespVO>>('/pms/pm/workbench/work-item-page', params)

/** 未读的站内信 */
export const getHomeUnreadMessageList = () =>
  get<NotifyMessageRespVO[]>('/system/notify-message/get-unread-list', { size: 20 })

/** 公司通知 */
export const getHomeNoticePage = (params: NoticePageReqVO) =>
  get<PageResult<NoticeRespVO>>('/system/notice/page', params)

/** 发给我的公告 */
export const getHomeAnnouncementPage = (params: OaAnnouncementPageReqVO) =>
  get<PageResult<OaAnnouncementRespVO>>('/oa/announcement/received-page', params)

/** 我的工作汇报 */
export const getHomeWorkReportPage = (params: OaWorkReportPageReqVO) =>
  get<PageResult<OaWorkReportRespVO>>('/oa/work-report/page', params)

/** 我的请假 */
export const getHomeLeavePage = (params: OaLeaveApplyPageReqVO) =>
  get<PageResult<OaLeaveApplyRespVO>>('/oa/leave-apply/page', params)

/** 最近浏览的文档 */
export const getHomeRecentDocuments = () =>
  get<PmsKnowledgeRecentListRespVO>('/pms/kb/view-record/recent-list')

/** 人员概况 */
export const getHomeEmployeeSummary = () =>
  get<HrmHrHomeStatisticsRespVO>('/hrm/home/hr-statistics-summary')
