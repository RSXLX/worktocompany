-- 在上游初始数据之上的调整，导入顺序见 README「数据库」一节：最后执行，可重复执行

SET NAMES utf8mb4;

-- ----------------------------
-- 1. 一级菜单：日常叫法与图标
-- ----------------------------
UPDATE `system_menu` SET `name` = '日常办公', `icon` = 'lucide:briefcase-business' WHERE `id` = 8200;
UPDATE `system_menu` SET `name` = '审批流程', `icon` = 'lucide:workflow' WHERE `id` = 148;
UPDATE `system_menu` SET `name` = '项目管理', `icon` = 'lucide:folder-kanban' WHERE `id` = 8000;
UPDATE `system_menu` SET `name` = '即时通讯', `icon` = 'lucide:messages-square' WHERE `id` = 1418;
UPDATE `system_menu` SET `name` = '人力资源', `icon` = 'lucide:users-round' WHERE `id` = 1476;
UPDATE `system_menu` SET `name` = '财务管理', `icon` = 'lucide:landmark' WHERE `id` = 1894;
UPDATE `system_menu` SET `name` = '客户管理', `icon` = 'lucide:handshake' WHERE `id` = 480;
UPDATE `system_menu` SET `name` = '进销存', `icon` = 'lucide:package' WHERE `id` = 597;
UPDATE `system_menu` SET `name` = '商城', `icon` = 'lucide:store' WHERE `id` = 449;
UPDATE `system_menu` SET `name` = '会员中心', `icon` = 'lucide:id-card' WHERE `id` = 373;
UPDATE `system_menu` SET `name` = '支付管理', `icon` = 'lucide:credit-card' WHERE `id` = 114;
UPDATE `system_menu` SET `name` = '公众号', `icon` = 'lucide:megaphone' WHERE `id` = 272;
UPDATE `system_menu` SET `name` = '生产制造', `icon` = 'lucide:factory' WHERE `id` = 959;
UPDATE `system_menu` SET `name` = '仓储管理', `icon` = 'lucide:warehouse' WHERE `id` = 1348;
UPDATE `system_menu` SET `name` = '物联网', `icon` = 'lucide:router' WHERE `id` = 860;
UPDATE `system_menu` SET `name` = '报表中心', `icon` = 'lucide:chart-pie' WHERE `id` = 207;
UPDATE `system_menu` SET `name` = 'AI 智能体', `icon` = 'lucide:sparkles' WHERE `id` = 791;
UPDATE `system_menu` SET `name` = '系统管理', `icon` = 'lucide:settings' WHERE `id` = 1;
UPDATE `system_menu` SET `name` = '基础设施', `icon` = 'lucide:server' WHERE `id` = 2;

-- 与「工作台」（系统首页）区分开
UPDATE `system_menu` SET `name` = 'OA 首页' WHERE `path` = 'home' AND `parent_id` = 8200;

-- ----------------------------
-- 2. 考勤字典：补上请假、出差（审批通过后自动写入的考勤记录会用到）
-- ----------------------------
INSERT INTO `system_dict_data` (`sort`, `label`, `value`, `dict_type`, `status`, `color_type`, `css_class`, `remark`, `creator`, `updater`)
SELECT t.`sort`, t.`label`, t.`value`, t.`dict_type`, 0, t.`color_type`, '', '', '1', '1'
FROM (
  SELECT 3 AS `sort`, '请假' AS `label`, '3' AS `value`, 'oa_attendance_type' AS `dict_type`, 'warning' AS `color_type`
  UNION ALL SELECT 4, '出差', '4', 'oa_attendance_type', 'info'
  UNION ALL SELECT 4, '请假', '4', 'oa_attendance_status', 'warning'
  UNION ALL SELECT 5, '出差', '5', 'oa_attendance_status', 'info'
) t
WHERE NOT EXISTS (
  SELECT 1 FROM `system_dict_data` d WHERE d.`dict_type` = t.`dict_type` AND d.`value` = t.`value` AND d.`deleted` = b'0'
);

-- ----------------------------
-- 3. 积木报表、积木仪表盘：需要另外导入它们自己的表，默认停用菜单
-- ----------------------------
UPDATE `system_menu` SET `status` = 1 WHERE `id` IN (208, 919);

-- ----------------------------
-- 4. 站内信模板：后端按编码查找，缺了会让对应操作失败
-- ----------------------------
INSERT INTO `system_notify_template` (`name`, `code`, `nickname`, `content`, `type`, `params`, `status`, `remark`)
SELECT `name`, `code`, `nickname`, `content`, `type`, `params`, `status`, `remark` FROM (
  SELECT '日程开始提醒' AS `name`, 'oa_schedule_reminder' AS `code`, '日程助手' AS `nickname`, '日程“{scheduleTitle}”将于 {startTime} 开始，请提前安排好时间。' AS `content`, 2 AS `type`, '["scheduleTitle","startTime"]' AS `params`, 0 AS `status`, '' AS `remark`
  UNION ALL SELECT '会议开始提醒', 'oa_meeting_room_booking_reminder', '会议助手', '会议“{title}”将于 {startTime} 在{roomName}（{location}）开始，请准时参加。', 2, '["title","startTime","roomName","location"]', 0, ''
  UNION ALL SELECT '工作项指派通知', 'pms_work_item_assigned', '项目助手', '项目“{projectName}”的工作项 #{serialNumber}“{workItemName}”已指派给你。', 2, '["projectName","serialNumber","workItemName"]', 0, ''
  UNION ALL SELECT '知识文档分享通知', 'pms_knowledge_document_shared', '知识库', '有同事把文档“{documentTitle}”分享给你，可在知识库中查看。', 2, '["documentTitle"]', 0, ''
  UNION ALL SELECT '面试安排通知', 'hrm_recruit_interview_arranged', '人事助手', '候选人{candidateName}的第 {stageNumber} 轮面试安排在 {interviewTime}，请提前查看简历。', 2, '["candidateName","stageNumber","interviewTime"]', 0, ''
  UNION ALL SELECT '员工端开通通知', 'hrm_employee_opened', '人事助手', '{employeeName}，你的员工端已开通，可以查看个人档案、考勤、社保和工资条。', 2, '["employeeName"]', 0, ''
  UNION ALL SELECT '填写员工档案通知', 'hrm_employee_archive_fill', '人事助手', '{employeeName}，请在员工端补充个人档案，填写后由人事核对。', 2, '["employeeName"]', 0, ''
  UNION ALL SELECT '月度社保表生成通知', 'hrm_insurance_month_record_created', '人事助手', '{employeeName}，你 {year} 年 {month} 月的社保记录已生成，可在“我的社保”中查看。', 2, '["employeeName","year","month"]', 0, ''
  UNION ALL SELECT '绩效待办通知', 'hrm_performance_task_pending', '人事助手', '绩效计划“{planName}”的“{stageName}”等待你处理。', 2, '["planName","stageName"]', 0, ''
  UNION ALL SELECT '绩效处理结果通知', 'hrm_performance_process_result', '人事助手', '绩效计划“{planName}”的“{actionName}”有了结果：{result}', 2, '["planName","actionName","result"]', 0, ''
  UNION ALL SELECT '工资条发放通知', 'hrm_salary_slip_sent', '人事助手', '{employeeName}，你 {year} 年 {month} 月的工资条已发放，请在“我的工资条”中查看并确认。', 2, '["employeeName","year","month"]', 0, ''
) t
WHERE NOT EXISTS (SELECT 1 FROM `system_notify_template` o WHERE o.`code` = t.`code` AND o.`deleted` = b'0');

-- ----------------------------
-- 5. 薪资项目录：薪资设置里「同步薪资项」从这张表复制
-- ----------------------------
INSERT INTO `hrm_salary_option_template` (`code`, `parent_code`, `name`, `remark`, `system_flag`, `type`, `tax_enabled`, `visible`, `calculate_enabled`)
SELECT `code`, `parent_code`, `name`, `remark`, `system_flag`, `type`, `tax_enabled`, `visible`, `calculate_enabled` FROM (
  SELECT 10 AS `code`, 0 AS `parent_code`, '基本工资' AS `name`, '固定发放的工资' AS `remark`, 0 AS `system_flag`, 1 AS `type`, 1 AS `tax_enabled`, 1 AS `visible`, 1 AS `calculate_enabled`
  UNION ALL SELECT 10101, 10, '基本工资', '劳动合同约定的基本工资', 0, 1, 1, 1, 1
  UNION ALL SELECT 10102, 10, '岗位工资', '按岗位和职级确定', 0, 1, 1, 1, 1
  UNION ALL SELECT 20, 0, '津贴补贴', '每月固定的补贴', 0, 1, 1, 1, 1
  UNION ALL SELECT 20101, 20, '交通补贴', '销售、外勤岗位', 0, 1, 1, 1, 1
  UNION ALL SELECT 20102, 20, '通讯补贴', '管理和销售岗位', 0, 1, 1, 1, 1
  UNION ALL SELECT 20104, 20, '餐补', '按月发放', 0, 1, 1, 1, 1
  UNION ALL SELECT 30, 0, '浮动工资', '随考核结果变化', 0, 1, 1, 1, 1
  UNION ALL SELECT 30101, 30, '绩效工资', '标准额，按绩效系数发放', 0, 1, 1, 1, 1
  UNION ALL SELECT 40, 0, '奖金', '项目奖、季度奖等', 0, 1, 1, 1, 1
  UNION ALL SELECT 40101, 40, '全勤奖', '当月全勤发放', 0, 1, 1, 1, 1
  UNION ALL SELECT 40102, 40, '季度奖金', '按季度考核结果发放', 0, 1, 1, 1, 1
  UNION ALL SELECT 50, 0, '提成工资', '销售提成', 0, 1, 1, 1, 1
  UNION ALL SELECT 50101, 50, '销售提成', '按当月回款计算', 0, 1, 1, 1, 1
  UNION ALL SELECT 60, 0, '工龄工资', '按司龄发放', 0, 1, 1, 1, 1
  UNION ALL SELECT 60101, 60, '工龄工资', '满两年起每年 100 元', 0, 1, 1, 1, 1
  UNION ALL SELECT 130, 0, '税前补发', '补发以前月份', 0, 1, 1, 1, 1
  UNION ALL SELECT 130101, 130, '税前补发', NULL, 0, 1, 1, 1, 1
  UNION ALL SELECT 140, 0, '税前补扣', '补扣以前月份', 0, 0, 1, 1, 1
  UNION ALL SELECT 140101, 140, '税前补扣', '含入职、离职当月不满月的部分', 0, 0, 1, 1, 1
  UNION ALL SELECT 150, 0, '税后补发', NULL, 0, 1, 0, 1, 1
  UNION ALL SELECT 150101, 150, '税后补发', NULL, 0, 1, 0, 1, 1
  UNION ALL SELECT 160, 0, '税后补扣', NULL, 0, 0, 0, 1, 1
  UNION ALL SELECT 160101, 160, '税后补扣', NULL, 0, 0, 0, 1, 1
  UNION ALL SELECT 170, 0, '特殊计税', '单独计税的收入', 0, 1, 1, 1, 1
  UNION ALL SELECT 170101, 170, '年终奖', NULL, 0, 1, 1, 1, 1
  UNION ALL SELECT 180, 0, '加班工资', NULL, 1, 1, 1, 1, 1
  UNION ALL SELECT 180101, 180, '加班工资', '按已审批的加班时长', 1, 1, 1, 1, 1
  UNION ALL SELECT 190, 0, '考勤扣款明细', '只列明细，合计见考勤扣款合计', 1, 0, 0, 1, 1
  UNION ALL SELECT 190101, 190, '迟到扣款', NULL, 1, 0, 0, 1, 1
  UNION ALL SELECT 190102, 190, '早退扣款', NULL, 1, 0, 0, 1, 1
  UNION ALL SELECT 190103, 190, '旷工扣款', NULL, 1, 0, 0, 1, 1
  UNION ALL SELECT 190104, 190, '假期扣款', NULL, 1, 0, 0, 1, 1
  UNION ALL SELECT 190105, 190, '缺卡扣款', NULL, 1, 0, 0, 1, 1
  UNION ALL SELECT 190106, 190, '综合扣款', NULL, 1, 0, 0, 1, 1
  UNION ALL SELECT 200, 0, '考勤扣款', NULL, 1, 0, 1, 1, 1
  UNION ALL SELECT 200101, 200, '考勤扣款合计', NULL, 1, 0, 1, 1, 1
  UNION ALL SELECT 100, 0, '代扣代缴', '个人承担的社保和公积金', 1, 0, 0, 1, 1
  UNION ALL SELECT 100101, 100, '个人社保', NULL, 1, 0, 0, 1, 1
  UNION ALL SELECT 100102, 100, '个人公积金', NULL, 1, 0, 0, 1, 1
  UNION ALL SELECT 110, 0, '企业社保', '公司承担，不影响实发', 1, 2, 0, 1, 1
  UNION ALL SELECT 110101, 110, '公司社保', NULL, 1, 2, 0, 1, 1
  UNION ALL SELECT 120, 0, '企业公积金', '公司承担，不影响实发', 1, 2, 0, 1, 1
  UNION ALL SELECT 120101, 120, '公司公积金', NULL, 1, 2, 0, 1, 1
  UNION ALL SELECT 210, 0, '应发工资', NULL, 1, 2, 0, 1, 1
  UNION ALL SELECT 210101, 210, '应发工资', NULL, 1, 2, 0, 1, 1
  UNION ALL SELECT 220, 0, '应税工资', NULL, 1, 2, 0, 1, 1
  UNION ALL SELECT 220101, 220, '应税工资', NULL, 1, 2, 0, 1, 1
  UNION ALL SELECT 230, 0, '个人所得税', NULL, 1, 2, 0, 1, 1
  UNION ALL SELECT 230101, 230, '个人所得税', NULL, 1, 2, 0, 1, 1
  UNION ALL SELECT 240, 0, '实发工资', NULL, 1, 2, 0, 1, 1
  UNION ALL SELECT 240101, 240, '实发工资', NULL, 1, 2, 0, 1, 1
  UNION ALL SELECT 250, 0, '截至上月累计', '个税累计预扣用', 1, 2, 0, 0, 1
  UNION ALL SELECT 250101, 250, '累计收入额（截至上月）', NULL, 1, 2, 0, 0, 1
  UNION ALL SELECT 250102, 250, '累计减除费用（截至上月）', NULL, 1, 2, 0, 0, 1
  UNION ALL SELECT 250103, 250, '累计专项扣除（截至上月）', NULL, 1, 2, 0, 0, 1
  UNION ALL SELECT 250105, 250, '累计已预缴税额', NULL, 1, 2, 0, 0, 1
  UNION ALL SELECT 260, 0, '专项附加扣除累计', '填本年累计金额', 1, 2, 0, 0, 1
  UNION ALL SELECT 260101, 260, '累计子女教育', NULL, 1, 2, 0, 0, 1
  UNION ALL SELECT 260102, 260, '累计住房租金', NULL, 1, 2, 0, 0, 1
  UNION ALL SELECT 260103, 260, '累计住房贷款利息', NULL, 1, 2, 0, 0, 1
  UNION ALL SELECT 260104, 260, '累计赡养老人', NULL, 1, 2, 0, 0, 1
  UNION ALL SELECT 260105, 260, '累计继续教育', NULL, 1, 2, 0, 0, 1
  UNION ALL SELECT 270, 0, '本月累计', '个税累计预扣用', 1, 2, 0, 0, 1
  UNION ALL SELECT 270101, 270, '累计收入额', NULL, 1, 2, 0, 0, 1
  UNION ALL SELECT 270102, 270, '累计减除费用', NULL, 1, 2, 0, 0, 1
  UNION ALL SELECT 270103, 270, '累计专项扣除', NULL, 1, 2, 0, 0, 1
  UNION ALL SELECT 270104, 270, '累计专项附加扣除', NULL, 1, 2, 0, 0, 1
  UNION ALL SELECT 270105, 270, '累计应纳税所得额', NULL, 1, 2, 0, 0, 1
  UNION ALL SELECT 270106, 270, '累计应纳税额', NULL, 1, 2, 0, 0, 1
) t
WHERE NOT EXISTS (SELECT 1 FROM `hrm_salary_option_template` o WHERE o.`code` = t.`code` AND o.`deleted` = b'0');
