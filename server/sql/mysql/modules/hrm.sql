-- yudao-module-hrm：50 张表
-- 由 scripts/db/generate_schema.py 从实体类与单元测试建表语句生成，请勿手工修改

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS `hrm_employee`;
CREATE TABLE `hrm_employee` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '员工编号',
  `name` varchar(255) DEFAULT NULL COMMENT '员工姓名',
  `job_number` varchar(64) DEFAULT NULL COMMENT '工号',
  `user_id` bigint DEFAULT NULL COMMENT '后台用户编号',
  `mobile` varchar(255) DEFAULT NULL COMMENT '手机号码',
  `country` varchar(64) DEFAULT NULL COMMENT '国家或地区',
  `nation` varchar(64) DEFAULT NULL COMMENT '民族',
  `id_type` tinyint DEFAULT NULL COMMENT '证件类型',
  `id_number` varchar(255) DEFAULT NULL COMMENT '证件号码',
  `sex` tinyint DEFAULT NULL COMMENT '性别',
  `email` varchar(255) DEFAULT NULL COMMENT '邮箱',
  `native_place` varchar(128) DEFAULT NULL COMMENT '籍贯',
  `birthday` datetime DEFAULT NULL COMMENT '出生时间',
  `age` int DEFAULT NULL COMMENT '年龄',
  `address` varchar(255) DEFAULT NULL COMMENT '户籍地址',
  `highest_education` tinyint DEFAULT NULL COMMENT '最高学历',
  `dept_id` bigint DEFAULT NULL COMMENT '部门编号',
  `leader_employee_id` bigint DEFAULT NULL COMMENT '直属上级员工编号',
  `entry_status` tinyint DEFAULT NULL COMMENT '入职状态',
  `status` tinyint DEFAULT NULL COMMENT '员工状态',
  `type` tinyint DEFAULT NULL COMMENT '聘用形式',
  `entry_time` datetime DEFAULT NULL COMMENT '入职时间',
  `probation` int DEFAULT NULL COMMENT '试用期，单位：月',
  `regular_time` datetime DEFAULT NULL COMMENT '转正时间',
  `leave_time` datetime DEFAULT NULL COMMENT '离职时间',
  `post_name` varchar(255) DEFAULT NULL COMMENT '职位名称',
  `post_level` varchar(255) DEFAULT NULL COMMENT '岗位职级',
  `work_city` varchar(64) DEFAULT NULL COMMENT '工作城市',
  `work_address` varchar(255) DEFAULT NULL COMMENT '工作地址',
  `work_detail_address` varchar(255) DEFAULT NULL COMMENT '工作详细地址',
  `channel_id` bigint DEFAULT NULL COMMENT '招聘渠道编号',
  `company_age_start_time` datetime DEFAULT NULL COMMENT '司龄开始时间',
  `company_age` int DEFAULT NULL COMMENT '司龄，单位：年',
  `candidate_id` bigint DEFAULT NULL COMMENT '招聘候选人编号',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 员工档案';

DROP TABLE IF EXISTS `hrm_employee_education_experience`;
CREATE TABLE `hrm_employee_education_experience` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '教育经历编号',
  `employee_id` bigint DEFAULT NULL COMMENT '员工编号',
  `education` tinyint DEFAULT NULL COMMENT '学历',
  `graduate_school` varchar(255) DEFAULT NULL COMMENT '毕业院校',
  `major` varchar(255) DEFAULT NULL COMMENT '专业',
  `admission_time` datetime DEFAULT NULL COMMENT '入学日期',
  `graduation_time` datetime DEFAULT NULL COMMENT '毕业日期',
  `teaching_methods` tinyint DEFAULT NULL COMMENT '教学方式',
  `first_degree` bit(1) DEFAULT NULL COMMENT '是否第一学历',
  `sort` int DEFAULT NULL COMMENT '显示顺序',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 员工教育经历';

DROP TABLE IF EXISTS `hrm_employee_work_experience`;
CREATE TABLE `hrm_employee_work_experience` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '工作经历编号',
  `employee_id` bigint DEFAULT NULL COMMENT '员工编号',
  `work_unit` varchar(255) DEFAULT NULL COMMENT '工作单位',
  `post_name` varchar(255) DEFAULT NULL COMMENT '职务',
  `start_time` datetime DEFAULT NULL COMMENT '工作开始日期',
  `end_time` datetime DEFAULT NULL COMMENT '工作结束日期',
  `reason` varchar(1024) DEFAULT NULL COMMENT '离职原因',
  `witness_name` varchar(255) DEFAULT NULL COMMENT '证明人',
  `witness_phone` varchar(32) DEFAULT NULL COMMENT '证明人手机号',
  `remark` varchar(500) DEFAULT NULL COMMENT '工作备注',
  `sort` int DEFAULT NULL COMMENT '显示顺序',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 员工工作经历';

DROP TABLE IF EXISTS `hrm_employee_training_experience`;
CREATE TABLE `hrm_employee_training_experience` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '培训经历编号',
  `employee_id` bigint DEFAULT NULL COMMENT '员工编号',
  `course` varchar(128) DEFAULT NULL COMMENT '培训课程',
  `organization_name` varchar(128) DEFAULT NULL COMMENT '培训机构名称',
  `start_time` datetime DEFAULT NULL COMMENT '培训开始日期',
  `end_time` datetime DEFAULT NULL COMMENT '培训结束日期',
  `duration` varchar(64) DEFAULT NULL COMMENT '培训时长',
  `result` varchar(64) DEFAULT NULL COMMENT '培训成绩',
  `certificate_name` varchar(128) DEFAULT NULL COMMENT '培训证书名称',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `sort` int DEFAULT NULL COMMENT '显示顺序',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 员工培训经历';

DROP TABLE IF EXISTS `hrm_employee_certificate`;
CREATE TABLE `hrm_employee_certificate` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '证书编号',
  `employee_id` bigint DEFAULT NULL COMMENT '员工编号',
  `name` varchar(255) DEFAULT NULL COMMENT '证书名称',
  `level` varchar(255) DEFAULT NULL COMMENT '证书级别',
  `no` varchar(255) DEFAULT NULL COMMENT '证书编号',
  `start_time` datetime DEFAULT NULL COMMENT '有效开始日期',
  `end_time` datetime DEFAULT NULL COMMENT '有效结束日期',
  `issuing_authority` varchar(255) DEFAULT NULL COMMENT '发证机构',
  `issuing_time` datetime DEFAULT NULL COMMENT '发证日期',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `sort` int DEFAULT NULL COMMENT '显示顺序',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 员工证书';

DROP TABLE IF EXISTS `hrm_employee_contact`;
CREATE TABLE `hrm_employee_contact` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '联系人编号',
  `employee_id` bigint DEFAULT NULL COMMENT '员工编号',
  `name` varchar(64) DEFAULT NULL COMMENT '联系人名称',
  `relation` varchar(64) DEFAULT NULL COMMENT '与员工的关系',
  `phone` varchar(40) DEFAULT NULL COMMENT '联系人电话',
  `work_unit` varchar(128) DEFAULT NULL COMMENT '联系人工作单位',
  `post_name` varchar(128) DEFAULT NULL COMMENT '联系人职务',
  `address` varchar(255) DEFAULT NULL COMMENT '联系人地址',
  `sort` int DEFAULT NULL COMMENT '显示顺序',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 员工联系人';

DROP TABLE IF EXISTS `hrm_employee_contract`;
CREATE TABLE `hrm_employee_contract` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '合同编号',
  `employee_id` bigint DEFAULT NULL COMMENT '员工编号',
  `no` varchar(128) DEFAULT NULL COMMENT '合同编号',
  `type` tinyint DEFAULT NULL COMMENT '合同类型',
  `start_time` datetime DEFAULT NULL COMMENT '合同开始日期',
  `end_time` datetime DEFAULT NULL COMMENT '合同结束日期',
  `term` int DEFAULT NULL COMMENT '合同期限，单位：年',
  `status` tinyint DEFAULT NULL COMMENT '合同状态',
  `sign_company` varchar(255) DEFAULT NULL COMMENT '签约公司',
  `sign_time` datetime DEFAULT NULL COMMENT '合同签订日期',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `expire_remind` bit(1) DEFAULT NULL COMMENT '是否到期提醒',
  `sort` int DEFAULT NULL COMMENT '显示顺序',
  `file_urls` text NULL COMMENT '附件地址数组',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 员工合同';

DROP TABLE IF EXISTS `hrm_employee_file`;
CREATE TABLE `hrm_employee_file` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '附件编号',
  `employee_id` bigint DEFAULT NULL COMMENT '员工编号',
  `type` tinyint DEFAULT NULL COMMENT '附件类型',
  `url` varchar(512) DEFAULT NULL COMMENT '附件地址',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 员工材料附件';

DROP TABLE IF EXISTS `hrm_employee_change_record`;
CREATE TABLE `hrm_employee_change_record` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '异动记录编号',
  `employee_id` bigint DEFAULT NULL COMMENT '员工编号',
  `type` tinyint DEFAULT NULL COMMENT '异动类型',
  `reason` tinyint DEFAULT NULL COMMENT '异动原因',
  `old_dept_id` bigint DEFAULT NULL COMMENT '原部门编号',
  `new_dept_id` bigint DEFAULT NULL COMMENT '新部门编号',
  `old_post_name` varchar(255) DEFAULT NULL COMMENT '原岗位',
  `new_post_name` varchar(255) DEFAULT NULL COMMENT '新岗位',
  `old_post_level` varchar(255) DEFAULT NULL COMMENT '原职级',
  `new_post_level` varchar(255) DEFAULT NULL COMMENT '新职级',
  `old_work_address` varchar(255) DEFAULT NULL COMMENT '原工作地点',
  `new_work_address` varchar(255) DEFAULT NULL COMMENT '新工作地点',
  `old_leader_employee_id` bigint DEFAULT NULL COMMENT '原直属上级员工编号',
  `new_leader_employee_id` bigint DEFAULT NULL COMMENT '新直属上级员工编号',
  `probation` int DEFAULT NULL COMMENT '试用期，单位：月',
  `effect_time` datetime DEFAULT NULL COMMENT '生效日期',
  `applied_time` datetime DEFAULT NULL COMMENT '实际生效时间',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 员工异动记录';

DROP TABLE IF EXISTS `hrm_employee_quit_info`;
CREATE TABLE `hrm_employee_quit_info` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '离职信息编号',
  `employee_id` bigint DEFAULT NULL COMMENT '员工编号',
  `plan_quit_time` datetime DEFAULT NULL COMMENT '计划离职时间',
  `apply_quit_time` datetime DEFAULT NULL COMMENT '申请离职时间',
  `salary_settlement_time` datetime DEFAULT NULL COMMENT '薪资结算时间',
  `type` tinyint DEFAULT NULL COMMENT '离职类型',
  `reason` tinyint DEFAULT NULL COMMENT '离职原因',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `old_employee_status` tinyint DEFAULT NULL COMMENT '离职前员工状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 员工离职信息';

DROP TABLE IF EXISTS `hrm_attendance_leave`;
CREATE TABLE `hrm_attendance_leave` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '请假记录编号',
  `employee_id` bigint DEFAULT NULL COMMENT '员工编号',
  `type` varchar(64) DEFAULT NULL COMMENT '请假类型',
  `start_time` datetime DEFAULT NULL COMMENT '请假开始时间',
  `end_time` datetime DEFAULT NULL COMMENT '请假结束时间',
  `day` decimal(10,2) DEFAULT NULL COMMENT '请假时长',
  `reason` varchar(300) DEFAULT NULL COMMENT '请假理由',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `approval_status` tinyint DEFAULT NULL COMMENT '审批状态',
  `process_instance_id` varchar(64) DEFAULT NULL COMMENT 'BPM 流程实例编号',
  `approval_time` datetime DEFAULT NULL COMMENT '审批完成时间',
  `approval_reason` varchar(500) DEFAULT NULL COMMENT '审批或取消原因',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_hrm_attendance_leave_process_instance_id` (`process_instance_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 考勤请假';

DROP TABLE IF EXISTS `hrm_config`;
CREATE TABLE `hrm_config` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `type` tinyint DEFAULT NULL COMMENT '配置类型',
  `value` varchar(255) DEFAULT NULL COMMENT '配置值',
  `sort` int DEFAULT NULL COMMENT '显示顺序',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 通用业务配置';

DROP TABLE IF EXISTS `hrm_employee_personal_note`;
CREATE TABLE `hrm_employee_personal_note` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `employee_id` bigint DEFAULT NULL COMMENT '所属员工编号',
  `content` varchar(1024) DEFAULT NULL COMMENT '备忘内容',
  `reminder_time` datetime DEFAULT NULL COMMENT '提醒时间',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 员工个人备忘';

DROP TABLE IF EXISTS `hrm_recruit_post_type`;
CREATE TABLE `hrm_recruit_post_type` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '职位类型编号',
  `name` varchar(40) DEFAULT NULL COMMENT '类型名称',
  `parent_id` bigint DEFAULT NULL COMMENT '父类型编号',
  `sort` int DEFAULT NULL COMMENT '显示顺序',
  `status` tinyint DEFAULT NULL COMMENT '状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 招聘职位类型';

DROP TABLE IF EXISTS `hrm_recruit_channel`;
CREATE TABLE `hrm_recruit_channel` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '招聘渠道编号',
  `system_flag` bit(1) DEFAULT b'0' COMMENT '是否系统内置',
  `status` tinyint DEFAULT NULL COMMENT '状态',
  `name` varchar(255) DEFAULT NULL COMMENT '渠道名称',
  `sort` int DEFAULT NULL COMMENT '显示顺序',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 招聘渠道';

DROP TABLE IF EXISTS `hrm_recruit_post`;
CREATE TABLE `hrm_recruit_post` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '招聘职位编号',
  `post_name` varchar(255) DEFAULT NULL COMMENT '职位名称',
  `dept_id` bigint DEFAULT NULL COMMENT '部门编号',
  `job_nature` tinyint DEFAULT NULL COMMENT '工作性质',
  `area_id` int DEFAULT NULL COMMENT '工作城市地区编号',
  `recruit_num` int DEFAULT NULL COMMENT '招聘人数',
  `reason` varchar(255) DEFAULT NULL COMMENT '招聘原因',
  `work_time` tinyint DEFAULT NULL COMMENT '工作经验要求',
  `education_require` tinyint DEFAULT NULL COMMENT '学历要求',
  `min_salary` decimal(10,2) DEFAULT NULL COMMENT '最低薪资',
  `max_salary` decimal(10,2) DEFAULT NULL COMMENT '最高薪资',
  `salary_unit` tinyint DEFAULT NULL COMMENT '薪资单位',
  `min_age` int DEFAULT NULL COMMENT '最小年龄',
  `max_age` int DEFAULT NULL COMMENT '最大年龄',
  `latest_entry_time` datetime DEFAULT NULL COMMENT '最迟到岗时间',
  `owner_employee_id` bigint DEFAULT NULL COMMENT '招聘负责人员工编号',
  `interview_employee_ids` varchar(1024) DEFAULT NULL COMMENT '面试官员工编号数组',
  `description` text NULL COMMENT '职位描述',
  `emergency_level` tinyint DEFAULT NULL COMMENT '紧急程度',
  `post_type_id` bigint DEFAULT NULL COMMENT '职位类型编号',
  `status` tinyint DEFAULT NULL COMMENT '职位状态',
  `stop_reason` varchar(255) DEFAULT NULL COMMENT '停止原因',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 招聘职位';

DROP TABLE IF EXISTS `hrm_recruit_candidate`;
CREATE TABLE `hrm_recruit_candidate` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '候选人编号',
  `name` varchar(255) DEFAULT NULL COMMENT '候选人姓名',
  `mobile` varchar(255) DEFAULT NULL COMMENT '手机号码',
  `sex` tinyint DEFAULT NULL COMMENT '性别',
  `age` int DEFAULT NULL COMMENT '年龄',
  `email` varchar(255) DEFAULT NULL COMMENT '邮箱',
  `post_id` bigint DEFAULT NULL COMMENT '应聘职位编号',
  `stage_number` int DEFAULT NULL COMMENT '面试轮次',
  `work_time` int DEFAULT NULL COMMENT '工作年限，单位：年',
  `education` tinyint DEFAULT NULL COMMENT '学历',
  `graduate_school` varchar(255) DEFAULT NULL COMMENT '毕业院校',
  `latest_work_place` varchar(255) DEFAULT NULL COMMENT '最近工作单位',
  `channel_id` bigint DEFAULT NULL COMMENT '招聘渠道编号',
  `remark` varchar(255) DEFAULT NULL COMMENT '备注',
  `status` tinyint DEFAULT NULL COMMENT '候选人状态',
  `eliminate` varchar(255) DEFAULT NULL COMMENT '淘汰原因',
  `status_update_time` datetime DEFAULT NULL COMMENT '状态更新时间',
  `entry_time` datetime DEFAULT NULL COMMENT '入职时间',
  `resume_urls` text NULL COMMENT '简历附件地址数组',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 招聘候选人';

DROP TABLE IF EXISTS `hrm_recruit_interview`;
CREATE TABLE `hrm_recruit_interview` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '面试编号',
  `candidate_id` bigint DEFAULT NULL COMMENT '候选人编号',
  `type` tinyint DEFAULT NULL COMMENT '面试方式',
  `stage_number` int DEFAULT NULL COMMENT '面试轮次',
  `interview_employee_id` bigint DEFAULT NULL COMMENT '主面试官员工编号',
  `other_interview_employee_ids` varchar(1024) DEFAULT NULL COMMENT '其他面试官员工编号数组',
  `interview_time` datetime DEFAULT NULL COMMENT '面试时间',
  `address` varchar(255) DEFAULT NULL COMMENT '面试地址',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `result` tinyint DEFAULT NULL COMMENT '面试结果',
  `evaluate` varchar(255) DEFAULT NULL COMMENT '面试评价',
  `cancel_reason` varchar(255) DEFAULT NULL COMMENT '取消原因',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 招聘面试记录';

DROP TABLE IF EXISTS `hrm_attendance_group`;
CREATE TABLE `hrm_attendance_group` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '考勤组编号',
  `name` varchar(50) DEFAULT NULL COMMENT '考勤组名称',
  `dept_ids` text NULL COMMENT '适用部门编号',
  `employee_ids` text NULL COMMENT '适用员工编号',
  `open_wifi_card` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否启用 WiFi 打卡',
  `open_point_card` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否启用定位打卡',
  `shifts` longtext NULL COMMENT '班次配置',
  `rest` bit(1) NOT NULL DEFAULT b'1' COMMENT '是否法定节假日休息',
  `special_dates` text NULL COMMENT '特殊日期设置数组',
  `points` longtext NULL COMMENT '打卡地点配置',
  `wifis` longtext NULL COMMENT 'WiFi 打卡配置',
  `deduct_rule` text NULL COMMENT '扣款规则',
  `default_status` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否默认考勤组',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 考勤组';

DROP TABLE IF EXISTS `hrm_attendance_holiday`;
CREATE TABLE `hrm_attendance_holiday` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '节假日编号',
  `date` datetime DEFAULT NULL COMMENT '日期',
  `type` tinyint DEFAULT 2 COMMENT '日期类型',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 考勤节假日';

DROP TABLE IF EXISTS `hrm_attendance_clock`;
CREATE TABLE `hrm_attendance_clock` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '打卡记录编号',
  `employee_id` bigint DEFAULT NULL COMMENT '员工编号',
  `clock_time` datetime DEFAULT NULL COMMENT '打卡时间',
  `type` tinyint DEFAULT NULL COMMENT '打卡类型',
  `attendance_time` datetime DEFAULT NULL COMMENT '应打卡时间',
  `source_type` tinyint DEFAULT 2 COMMENT '打卡来源',
  `status` tinyint DEFAULT 0 COMMENT '打卡状态',
  `stage` int DEFAULT 1 COMMENT '打卡阶段',
  `address` varchar(255) DEFAULT NULL COMMENT '打卡地址',
  `longitude` decimal(10,6) DEFAULT NULL COMMENT '经度',
  `latitude` decimal(10,6) DEFAULT NULL COMMENT '纬度',
  `ssid` varchar(50) DEFAULT NULL COMMENT 'WiFi 名称',
  `mac` varchar(50) DEFAULT NULL COMMENT 'WiFi MAC 地址',
  `remark` varchar(255) DEFAULT NULL COMMENT '备注',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 考勤打卡记录';

DROP TABLE IF EXISTS `hrm_salary_config`;
CREATE TABLE `hrm_salary_config` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `cycle_start_day` int DEFAULT NULL COMMENT '计薪周期开始日',
  `cycle_end_day` int DEFAULT NULL COMMENT '计薪周期结束日',
  `social_security_month_type` tinyint DEFAULT NULL COMMENT '社保对应月份类型',
  `start_year` int DEFAULT NULL COMMENT '工资开始年份',
  `start_month` int DEFAULT NULL COMMENT '工资开始月份',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_hrm_salary_config_tenant_id` (`tenant_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 计薪配置';

DROP TABLE IF EXISTS `hrm_salary_tax_rule`;
CREATE TABLE `hrm_salary_tax_rule` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(64) DEFAULT NULL COMMENT '计税规则名称',
  `type` tinyint DEFAULT NULL COMMENT '计税类型',
  `tax_enabled` bit(1) DEFAULT NULL COMMENT '是否计税',
  `threshold` decimal(12,2) DEFAULT NULL COMMENT '起征阈值',
  `decimal_scale` int DEFAULT NULL COMMENT '小数位数',
  `cycle_type` tinyint DEFAULT NULL COMMENT '计税周期类型',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 计税规则';

DROP TABLE IF EXISTS `hrm_salary_group`;
CREATE TABLE `hrm_salary_group` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(64) DEFAULT NULL COMMENT '薪资组名称',
  `salary_standard` decimal(12,2) DEFAULT NULL COMMENT '月计薪标准',
  `change_rule` varchar(255) DEFAULT NULL COMMENT '转正、调薪月规则',
  `dept_ids` longtext NULL COMMENT '适用部门编号列表',
  `employee_ids` longtext NULL COMMENT '适用员工编号列表',
  `tax_rule_id` bigint DEFAULT NULL COMMENT '计税规则编号',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 薪资组';

DROP TABLE IF EXISTS `hrm_salary_option_template`;
CREATE TABLE `hrm_salary_option_template` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '标准薪资项编号',
  `code` int NOT NULL COMMENT '薪资项编码',
  `parent_code` int NOT NULL DEFAULT 0 COMMENT '父薪资项编码',
  `name` varchar(64) DEFAULT NULL COMMENT '薪资项名称',
  `remark` varchar(255) DEFAULT NULL COMMENT '备注',
  `system_flag` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否系统默认项',
  `type` tinyint NOT NULL DEFAULT 1 COMMENT '薪资项类型',
  `tax_enabled` bit(1) NOT NULL DEFAULT b'1' COMMENT '是否计税',
  `visible` bit(1) NOT NULL DEFAULT b'1' COMMENT '是否显示',
  `calculate_enabled` bit(1) NOT NULL DEFAULT b'1' COMMENT '是否参与计算',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_hrm_salary_option_template_code` (`code`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 标准薪资项目录';

DROP TABLE IF EXISTS `hrm_salary_option`;
CREATE TABLE `hrm_salary_option` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '薪资项编号',
  `code` int NOT NULL COMMENT '薪资项编码',
  `parent_code` int NOT NULL DEFAULT 0 COMMENT '父薪资项编码',
  `name` varchar(64) DEFAULT NULL COMMENT '薪资项名称',
  `remark` varchar(255) DEFAULT NULL COMMENT '备注',
  `system_flag` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否系统默认项',
  `template_id` bigint DEFAULT NULL COMMENT '标准薪资项目录编号（可选）',
  `type` tinyint NOT NULL DEFAULT 1 COMMENT '薪资项类型',
  `tax_enabled` bit(1) NOT NULL DEFAULT b'1' COMMENT '是否计税',
  `visible` bit(1) NOT NULL DEFAULT b'1' COMMENT '是否显示',
  `calculate_enabled` bit(1) NOT NULL DEFAULT b'1' COMMENT '是否参与计算',
  `enabled` bit(1) NOT NULL DEFAULT b'1' COMMENT '是否启用',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_hrm_salary_option_tenant_code` (`tenant_id`, `code`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 工资表薪资项';

DROP TABLE IF EXISTS `hrm_salary_employee_info`;
CREATE TABLE `hrm_salary_employee_info` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `employee_id` bigint NOT NULL COMMENT '员工编号',
  `change_reason` tinyint DEFAULT NULL COMMENT '定薪、调薪原因',
  `effect_time` datetime DEFAULT NULL COMMENT '生效时间',
  `change_type` tinyint DEFAULT NULL COMMENT '薪资信息变更类型',
  `probation_salary` decimal(12,2) DEFAULT NULL COMMENT '试用期工资',
  `regular_salary` decimal(12,2) DEFAULT NULL COMMENT '正式工资',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `salary_options` longtext NULL COMMENT '正式薪资项',
  `probation_salary_options` longtext NULL COMMENT '试用期薪资项',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_hrm_salary_employee_info_employee_id` (`employee_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 员工薪资信息';

DROP TABLE IF EXISTS `hrm_salary_change_record`;
CREATE TABLE `hrm_salary_change_record` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `employee_id` bigint DEFAULT NULL COMMENT '员工编号',
  `type` tinyint DEFAULT NULL COMMENT '记录类型',
  `reason` tinyint DEFAULT NULL COMMENT '调整原因',
  `effect_time` datetime DEFAULT NULL COMMENT '生效时间',
  `before_total` decimal(12,2) DEFAULT NULL COMMENT '调整前正式薪资',
  `after_total` decimal(12,2) DEFAULT NULL COMMENT '调整后正式薪资',
  `probation_before_total` decimal(12,2) DEFAULT NULL COMMENT '调整前试用期薪资',
  `probation_after_total` decimal(12,2) DEFAULT NULL COMMENT '调整后试用期薪资',
  `salary_options` text NULL COMMENT '正式薪资项后态快照',
  `probation_salary_options` text NULL COMMENT '试用期薪资项后态快照',
  `status` tinyint DEFAULT NULL COMMENT '状态',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 定薪/调薪记录';

DROP TABLE IF EXISTS `hrm_salary_change_template`;
CREATE TABLE `hrm_salary_change_template` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '调薪模板编号',
  `name` varchar(64) DEFAULT NULL COMMENT '模板名称',
  `default_status` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否默认模板',
  `options` text NULL COMMENT '调薪项配置',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 调薪模板';

DROP TABLE IF EXISTS `hrm_salary_month_record`;
CREATE TABLE `hrm_salary_month_record` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `title` varchar(128) DEFAULT NULL COMMENT '工资表标题',
  `year` int DEFAULT NULL COMMENT '年份',
  `month` int DEFAULT NULL COMMENT '月份',
  `employee_count` int DEFAULT NULL COMMENT '员工人数',
  `start_time` datetime DEFAULT NULL COMMENT '计薪开始日期',
  `end_time` datetime DEFAULT NULL COMMENT '计薪结束日期',
  `expected_pay_salary` decimal(12,2) DEFAULT NULL COMMENT '应发工资',
  `personal_tax` decimal(12,2) DEFAULT NULL COMMENT '个人所得税',
  `real_pay_salary` decimal(12,2) DEFAULT NULL COMMENT '实发工资',
  `personal_insurance_amount` decimal(12,2) DEFAULT NULL COMMENT '个人社保金额',
  `personal_provident_fund_amount` decimal(12,2) DEFAULT NULL COMMENT '个人公积金金额',
  `corporate_insurance_amount` decimal(12,2) DEFAULT NULL COMMENT '公司社保金额',
  `corporate_provident_fund_amount` decimal(12,2) DEFAULT NULL COMMENT '公司公积金金额',
  `option_headers` longtext NULL COMMENT '薪资项表头快照',
  `status` tinyint DEFAULT NULL COMMENT '状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 月度工资表';

DROP TABLE IF EXISTS `hrm_salary_month_employee_record`;
CREATE TABLE `hrm_salary_month_employee_record` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `month_record_id` bigint DEFAULT NULL COMMENT '月度工资表编号',
  `employee_id` bigint DEFAULT NULL COMMENT '员工编号',
  `actual_work_day` decimal(10,2) DEFAULT NULL COMMENT '实际工作天数',
  `need_work_day` decimal(10,2) DEFAULT NULL COMMENT '应工作天数',
  `year` int DEFAULT NULL COMMENT '年份',
  `month` int DEFAULT NULL COMMENT '月份',
  `expected_pay_salary` decimal(12,2) DEFAULT NULL COMMENT '应发工资',
  `taxable_salary` decimal(12,2) DEFAULT NULL COMMENT '应税工资',
  `personal_tax` decimal(12,2) DEFAULT NULL COMMENT '个人所得税',
  `real_pay_salary` decimal(12,2) DEFAULT NULL COMMENT '实发工资',
  `option_values` longtext NULL COMMENT '薪资项值快照',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 员工月度工资记录';

DROP TABLE IF EXISTS `hrm_salary_slip_template`;
CREATE TABLE `hrm_salary_slip_template` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(64) DEFAULT NULL COMMENT '模板名称',
  `hide_empty` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否隐藏空项',
  `default_status` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否默认模板',
  `options` longtext NULL COMMENT '工资条模板项',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 工资条模板';

DROP TABLE IF EXISTS `hrm_salary_slip_send_record`;
CREATE TABLE `hrm_salary_slip_send_record` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `month_record_id` bigint DEFAULT NULL COMMENT '月度工资表编号',
  `employee_count` int DEFAULT NULL COMMENT '工资表总人数',
  `send_employee_count` int DEFAULT NULL COMMENT '本批次发放人数',
  `year` int DEFAULT NULL COMMENT '年份',
  `month` int DEFAULT NULL COMMENT '月份',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 工资条发放记录';

DROP TABLE IF EXISTS `hrm_salary_slip`;
CREATE TABLE `hrm_salary_slip` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `send_record_id` bigint DEFAULT NULL COMMENT '工资条发放记录编号',
  `month_employee_record_id` bigint DEFAULT NULL COMMENT '员工月度工资记录编号',
  `employee_id` bigint DEFAULT NULL COMMENT '员工编号',
  `year` int DEFAULT NULL COMMENT '年份',
  `month` int DEFAULT NULL COMMENT '月份',
  `read_status` tinyint DEFAULT NULL COMMENT '阅读状态',
  `real_pay_salary` decimal(12,2) DEFAULT NULL COMMENT '实发工资',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `options` longtext NULL COMMENT '工资条项',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 工资条';

DROP TABLE IF EXISTS `hrm_insurance_scheme`;
CREATE TABLE `hrm_insurance_scheme` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(64) DEFAULT NULL COMMENT '方案名称',
  `area_id` int DEFAULT NULL COMMENT '参保地区编号',
  `household_type` varchar(64) DEFAULT NULL COMMENT '户籍类型',
  `type` tinyint DEFAULT NULL COMMENT '方案类型',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 社保方案';

DROP TABLE IF EXISTS `hrm_insurance_scheme_project`;
CREATE TABLE `hrm_insurance_scheme_project` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `scheme_id` bigint DEFAULT NULL COMMENT '社保方案编号',
  `type` tinyint DEFAULT NULL COMMENT '项目类型',
  `name` varchar(64) DEFAULT NULL COMMENT '项目名称',
  `base_amount` decimal(12,2) DEFAULT NULL COMMENT '缴纳基数',
  `corporate_rate` decimal(10,2) DEFAULT NULL COMMENT '公司缴纳比例',
  `personal_rate` decimal(10,2) DEFAULT NULL COMMENT '个人缴纳比例',
  `corporate_amount` decimal(12,2) DEFAULT NULL COMMENT '公司缴纳金额',
  `personal_amount` decimal(12,2) DEFAULT NULL COMMENT '个人缴纳金额',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 社保方案项目';

DROP TABLE IF EXISTS `hrm_insurance_employee_info`;
CREATE TABLE `hrm_insurance_employee_info` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `employee_id` bigint DEFAULT NULL COMMENT '员工编号',
  `first_social_security` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否首次参保',
  `first_accumulation_fund` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否首次缴纳公积金',
  `social_security_number` varchar(64) DEFAULT NULL COMMENT '社保账号',
  `accumulation_fund_number` varchar(64) DEFAULT NULL COMMENT '公积金账号',
  `social_security_start_month` datetime DEFAULT NULL COMMENT '社保起缴月份',
  `scheme_id` bigint DEFAULT NULL COMMENT '社保方案编号',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 员工参保信息';

DROP TABLE IF EXISTS `hrm_employee_salary_card`;
CREATE TABLE `hrm_employee_salary_card` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `employee_id` bigint DEFAULT NULL COMMENT '员工编号',
  `bank_card_number` varchar(64) DEFAULT NULL COMMENT '银行卡号',
  `bank_area_id` int DEFAULT NULL COMMENT '开户地区编号',
  `bank_name` varchar(64) DEFAULT NULL COMMENT '银行名称',
  `bank_branch_name` varchar(128) DEFAULT NULL COMMENT '开户支行名称',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 员工工资卡';

DROP TABLE IF EXISTS `hrm_insurance_month_record`;
CREATE TABLE `hrm_insurance_month_record` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `title` varchar(128) DEFAULT NULL COMMENT '标题',
  `year` int DEFAULT NULL COMMENT '年份',
  `month` int DEFAULT NULL COMMENT '月份',
  `insured_employee_count` int DEFAULT NULL COMMENT '参保人数',
  `stopped_employee_count` int DEFAULT NULL COMMENT '停保人数',
  `status` tinyint DEFAULT NULL COMMENT '状态',
  `personal_insurance_amount` decimal(12,2) DEFAULT NULL COMMENT '个人社保金额',
  `personal_provident_fund_amount` decimal(12,2) DEFAULT NULL COMMENT '个人公积金金额',
  `corporate_insurance_amount` decimal(12,2) DEFAULT NULL COMMENT '公司社保金额',
  `corporate_provident_fund_amount` decimal(12,2) DEFAULT NULL COMMENT '公司公积金金额',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 月度社保表';

DROP TABLE IF EXISTS `hrm_insurance_month_employee_record`;
CREATE TABLE `hrm_insurance_month_employee_record` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `month_record_id` bigint DEFAULT NULL COMMENT '月度社保表编号',
  `employee_id` bigint DEFAULT NULL COMMENT '员工编号',
  `scheme_id` bigint DEFAULT NULL COMMENT '社保方案编号',
  `year` int DEFAULT NULL COMMENT '年份',
  `month` int DEFAULT NULL COMMENT '月份',
  `personal_insurance_amount` decimal(12,2) DEFAULT NULL COMMENT '个人社保金额',
  `personal_provident_fund_amount` decimal(12,2) DEFAULT NULL COMMENT '个人公积金金额',
  `corporate_insurance_amount` decimal(12,2) DEFAULT NULL COMMENT '公司社保金额',
  `corporate_provident_fund_amount` decimal(12,2) DEFAULT NULL COMMENT '公司公积金金额',
  `status` tinyint DEFAULT NULL COMMENT '参保状态',
  `projects` longtext NULL COMMENT '参保项目快照',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 员工月度社保记录';

DROP TABLE IF EXISTS `hrm_performance_assessment_template`;
CREATE TABLE `hrm_performance_assessment_template` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '绩效考核模板编号',
  `name` varchar(500) DEFAULT NULL COMMENT '模板名称',
  `illustrate` varchar(1000) DEFAULT NULL COMMENT '模板说明',
  `score_calculation` tinyint DEFAULT 1 COMMENT '计分方式',
  `upper_limit_type` tinyint DEFAULT 0 COMMENT '分数上限类型',
  `upper_limit_score` decimal(10,2) DEFAULT 100.00 COMMENT '分数上限',
  `dimension_count` int DEFAULT 0 COMMENT '维度数量',
  `quota_count` int DEFAULT 0 COMMENT '指标数量',
  `dimensions` longtext NULL COMMENT '考核维度配置',
  `status` tinyint DEFAULT 0 COMMENT '状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 绩效考核模板';

DROP TABLE IF EXISTS `hrm_performance_result_template`;
CREATE TABLE `hrm_performance_result_template` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '绩效结果模板编号',
  `name` varchar(255) DEFAULT NULL COMMENT '模板名称',
  `levels` longtext NULL COMMENT '结果等级配置',
  `status` tinyint DEFAULT 0 COMMENT '状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 绩效结果模板';

DROP TABLE IF EXISTS `hrm_performance_plan`;
CREATE TABLE `hrm_performance_plan` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '计划编号',
  `name` varchar(255) DEFAULT NULL COMMENT '计划名称',
  `cycle_type` tinyint DEFAULT NULL COMMENT '考核周期类型',
  `cycle` varchar(255) DEFAULT NULL COMMENT '考核周期',
  `quarter` tinyint DEFAULT NULL COMMENT '季度',
  `start_time` datetime DEFAULT NULL COMMENT '开始时间',
  `end_time` datetime DEFAULT NULL COMMENT '结束时间',
  `description` varchar(1000) DEFAULT NULL COMMENT '考核说明',
  `scopes` longtext NULL COMMENT '考评范围列表',
  `assessment_template_id` bigint DEFAULT NULL COMMENT '考核模板编号',
  `assessment_config` longtext NULL COMMENT '考核配置快照',
  `result_template_id` bigint DEFAULT NULL COMMENT '结果模板编号',
  `result_config` longtext NULL COMMENT '结果配置快照',
  `quota_setting_type` tinyint NOT NULL DEFAULT 1 COMMENT '指标制定类型',
  `target_confirmation` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否开启目标确认',
  `target_confirmation_stage` longtext NULL COMMENT '目标确认节点',
  `review_stages` longtext NULL COMMENT '评分阶段列表',
  `result_audit` bit(1) NOT NULL DEFAULT b'1' COMMENT '是否开启结果审核',
  `result_audit_stages` longtext NULL COMMENT '结果审核节点列表',
  `result_confirmation` bit(1) NOT NULL DEFAULT b'1' COMMENT '是否开启结果确认',
  `appeal_stages` longtext NULL COMMENT '申诉处理节点列表',
  `appeal_timeout_days` int NOT NULL DEFAULT 2 COMMENT '申诉超期天数',
  `appeal_timeout_action` tinyint NOT NULL DEFAULT 1 COMMENT '申诉超期处理动作',
  `sync_to_salary` bit(1) DEFAULT b'0' COMMENT '是否同步到薪资',
  `paid_for_month` varchar(20) DEFAULT NULL COMMENT '计薪月份',
  `stage_type` tinyint DEFAULT 0 COMMENT '当前业务阶段类型',
  `status` tinyint DEFAULT 2 COMMENT '计划状态',
  `operation_type` tinyint DEFAULT NULL COMMENT '当前可执行操作类型',
  `terminate_time` datetime DEFAULT NULL COMMENT '终止时间',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 绩效考核计划';

DROP TABLE IF EXISTS `hrm_performance_assessment`;
CREATE TABLE `hrm_performance_assessment` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '员工绩效考核编号',
  `plan_id` bigint DEFAULT NULL COMMENT '绩效计划编号',
  `employee_id` bigint DEFAULT NULL COMMENT '员工编号',
  `status` tinyint DEFAULT 2 COMMENT '考核状态',
  `process_status` tinyint DEFAULT 1 COMMENT '流程处理状态',
  `stage_type` tinyint DEFAULT 0 COMMENT '当前业务阶段类型',
  `stage_sort` int DEFAULT 0 COMMENT '当前阶段排序',
  `score` decimal(10,2) DEFAULT 0.00 COMMENT '综合得分',
  `result_level` varchar(64) DEFAULT NULL COMMENT '结果等级',
  `coefficient` decimal(10,2) DEFAULT 1.00 COMMENT '绩效系数',
  `target_confirmation_result` tinyint DEFAULT NULL COMMENT '目标确认结果',
  `target_confirmation_comment` varchar(1000) DEFAULT NULL COMMENT '目标确认意见',
  `target_confirmation_time` datetime DEFAULT NULL COMMENT '目标确认时间',
  `self_comment` text NULL COMMENT '自评说明',
  `reviewer_comment` text NULL COMMENT '他评说明',
  `result_comment` text NULL COMMENT '结果说明',
  `result_confirmation_time` datetime DEFAULT NULL COMMENT '结果确认时间',
  `result_audit_status` tinyint DEFAULT NULL COMMENT '结果审核状态',
  `result_audit_time` datetime DEFAULT NULL COMMENT '结果审核时间',
  `result_audit_reason` varchar(1000) DEFAULT NULL COMMENT '结果审核意见',
  `appeal_reason` varchar(1000) DEFAULT NULL COMMENT '申诉原因',
  `appeal_file_urls` text NULL COMMENT '申诉附件地址列表',
  `appeal_submit_time` datetime DEFAULT NULL COMMENT '申诉提交时间',
  `appeal_status` tinyint DEFAULT 0 COMMENT '申诉状态',
  `appeal_time` datetime DEFAULT NULL COMMENT '申诉完成时间',
  `appeal_comment` varchar(1000) DEFAULT NULL COMMENT '申诉处理意见',
  `archive_time` datetime DEFAULT NULL COMMENT '归档时间',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 员工绩效考核';

DROP TABLE IF EXISTS `hrm_performance_assessment_appeal_record`;
CREATE TABLE `hrm_performance_assessment_appeal_record` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '申诉记录编号',
  `assessment_id` bigint DEFAULT NULL COMMENT '员工绩效考核编号',
  `stage_id` bigint DEFAULT NULL COMMENT '员工绩效考核阶段编号',
  `status` tinyint DEFAULT NULL COMMENT '处理状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 员工绩效考核申诉记录';

DROP TABLE IF EXISTS `hrm_performance_assessment_action_record`;
CREATE TABLE `hrm_performance_assessment_action_record` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '动作记录编号',
  `assessment_id` bigint DEFAULT NULL COMMENT '员工绩效考核编号',
  `stage_id` bigint DEFAULT NULL COMMENT '员工绩效考核阶段编号',
  `employee_id` bigint DEFAULT NULL COMMENT '操作员工编号',
  `type` tinyint DEFAULT NULL COMMENT '动作类型',
  `title` varchar(128) DEFAULT NULL COMMENT '动作标题',
  `content` text NULL COMMENT '动作内容',
  `file_urls` text NULL COMMENT '附件地址列表',
  `status` tinyint DEFAULT NULL COMMENT '动作完成后的阶段状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 员工绩效考核动作记录';

DROP TABLE IF EXISTS `hrm_performance_assessment_stage`;
CREATE TABLE `hrm_performance_assessment_stage` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '考核阶段编号',
  `assessment_id` bigint DEFAULT NULL COMMENT '员工绩效考核编号',
  `type` tinyint DEFAULT NULL COMMENT '业务阶段类型',
  `name` varchar(128) DEFAULT NULL COMMENT '阶段名称',
  `handler_employee_id` bigint DEFAULT NULL COMMENT '实际处理员工编号',
  `rater_type` tinyint DEFAULT NULL COMMENT '评分人类型',
  `weight` decimal(10,2) DEFAULT NULL COMMENT '评分权重快照',
  `scoring_type` tinyint DEFAULT NULL COMMENT '评分方式快照',
  `visible_content` tinyint DEFAULT NULL COMMENT '评分内容可见范围快照',
  `required_setting` bit(1) DEFAULT NULL COMMENT '评语是否必填',
  `reject_authority` bit(1) DEFAULT NULL COMMENT '是否允许驳回',
  `sort` int NOT NULL DEFAULT 0 COMMENT '排序',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '阶段处理状态',
  `score` decimal(10,2) DEFAULT NULL COMMENT '阶段汇总得分',
  `result_level` varchar(64) DEFAULT NULL COMMENT '阶段结果等级',
  `comment` text NULL COMMENT '阶段意见',
  `reject_reason` varchar(1000) DEFAULT NULL COMMENT '最近一次驳回原因',
  `submit_time` datetime DEFAULT NULL COMMENT '提交时间',
  `deadline_time` datetime DEFAULT NULL COMMENT '截止时间',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 员工绩效考核阶段';

DROP TABLE IF EXISTS `hrm_performance_assessment_quota_score`;
CREATE TABLE `hrm_performance_assessment_quota_score` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '考核指标评分编号',
  `assessment_stage_id` bigint DEFAULT NULL COMMENT '员工绩效考核阶段编号',
  `assessment_quota_id` bigint DEFAULT NULL COMMENT '员工绩效考核指标编号',
  `score` decimal(10,2) DEFAULT NULL COMMENT '指标得分',
  `comment` varchar(1000) DEFAULT NULL COMMENT '指标评语',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 员工绩效考核指标评分';

DROP TABLE IF EXISTS `hrm_performance_assessment_dimension`;
CREATE TABLE `hrm_performance_assessment_dimension` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '考核维度编号',
  `assessment_id` bigint DEFAULT NULL COMMENT '员工绩效考核编号',
  `name` varchar(255) DEFAULT NULL COMMENT '维度名称',
  `quota_type` tinyint DEFAULT NULL COMMENT '指标类型',
  `weight` decimal(10,2) DEFAULT NULL COMMENT '维度权重',
  `remark` varchar(255) DEFAULT NULL COMMENT '备注',
  `allow_edit` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否允许员工编辑指标',
  `sort` int NOT NULL DEFAULT 0 COMMENT '排序',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 员工绩效考核维度';

DROP TABLE IF EXISTS `hrm_performance_assessment_quota`;
CREATE TABLE `hrm_performance_assessment_quota` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '考核指标编号',
  `assessment_id` bigint DEFAULT NULL COMMENT '员工绩效考核编号',
  `dimension_id` bigint DEFAULT NULL COMMENT '考核维度编号',
  `preset` bit(1) NOT NULL DEFAULT b'1' COMMENT '是否预置指标',
  `name` varchar(255) DEFAULT NULL COMMENT '指标名称',
  `description` varchar(1000) DEFAULT NULL COMMENT '指标说明',
  `standard` varchar(1000) DEFAULT NULL COMMENT '评分标准',
  `weight` decimal(10,2) DEFAULT 100.00 COMMENT '指标权重',
  `score_type` tinyint DEFAULT NULL COMMENT '评分类型',
  `target_value` varchar(1000) DEFAULT NULL COMMENT '目标值',
  `actual_value` varchar(1000) DEFAULT NULL COMMENT '实际值',
  `self_score` decimal(10,2) DEFAULT 0.00 COMMENT '自评汇总分',
  `reviewer_score` decimal(10,2) DEFAULT 0.00 COMMENT '他评汇总分',
  `final_score` decimal(10,2) DEFAULT 0.00 COMMENT '最终指标得分',
  `sort` int DEFAULT 0 COMMENT '排序',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'HRM 员工绩效考核指标';

SET FOREIGN_KEY_CHECKS = 1;
