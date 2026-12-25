-- yudao-module-oa：48 张表
-- 由 scripts/db/generate_schema.py 从实体类与单元测试建表语句生成，请勿手工修改

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS `oa_attendance`;
CREATE TABLE `oa_attendance` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '考勤编号',
  `user_id` bigint DEFAULT NULL COMMENT '用户编号',
  `type` tinyint DEFAULT NULL COMMENT '考勤类型',
  `status` tinyint DEFAULT NULL COMMENT '考勤状态',
  `attendance_time` datetime DEFAULT NULL COMMENT '考勤时间',
  `attendance_ip` varchar(64) DEFAULT NULL COMMENT '考勤 IP',
  `remark` varchar(500) DEFAULT NULL COMMENT '考勤备注',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 考勤';

DROP TABLE IF EXISTS `oa_schedule`;
CREATE TABLE `oa_schedule` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '日程编号',
  `type` tinyint DEFAULT NULL COMMENT '日程类型',
  `priority` tinyint DEFAULT NULL COMMENT '优先级',
  `title` varchar(255) DEFAULT NULL COMMENT '标题',
  `description` varchar(1000) DEFAULT NULL COMMENT '描述',
  `start_time` datetime DEFAULT NULL COMMENT '开始时间',
  `end_time` datetime DEFAULT NULL COMMENT '结束时间',
  `remind` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否提醒',
  `reminded` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否已提醒（创建人和参与人全部发送成功后标记）',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 日程';

DROP TABLE IF EXISTS `oa_schedule_participant`;
CREATE TABLE `oa_schedule_participant` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '参与记录编号',
  `schedule_id` bigint DEFAULT NULL COMMENT '日程编号',
  `user_id` bigint DEFAULT NULL COMMENT '参与人用户编号',
  `read_status` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否已读',
  `read_time` datetime DEFAULT NULL COMMENT '首次阅读时间',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  KEY `idx_schedule_id_user_id` (`schedule_id`, `user_id`, `deleted`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 日程参与人';

DROP TABLE IF EXISTS `oa_plan`;
CREATE TABLE `oa_plan` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '计划编号',
  `type` tinyint DEFAULT NULL COMMENT '计划类型',
  `status` tinyint DEFAULT NULL COMMENT '计划状态',
  `title` varchar(100) DEFAULT NULL COMMENT '标题',
  `label` varchar(255) DEFAULT NULL COMMENT '标签',
  `content` longtext NULL COMMENT '计划内容',
  `summary` text NULL COMMENT '计划总结',
  `comment` text NULL COMMENT '计划点评',
  `start_time` datetime DEFAULT NULL COMMENT '开始时间',
  `end_time` datetime DEFAULT NULL COMMENT '结束时间',
  `file_urls` longtext NULL COMMENT '附件地址列表',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 工作计划';

DROP TABLE IF EXISTS `oa_work_report`;
CREATE TABLE `oa_work_report` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '汇报编号',
  `no` varchar(64) DEFAULT NULL COMMENT '汇报单号',
  `type` tinyint DEFAULT NULL COMMENT '汇报类型',
  `status` tinyint DEFAULT NULL COMMENT '汇报状态',
  `dept_id` bigint DEFAULT NULL COMMENT '汇报人所属部门编号',
  `start_time` datetime DEFAULT NULL COMMENT '周期开始时间',
  `end_time` datetime DEFAULT NULL COMMENT '周期结束时间',
  `title` varchar(255) DEFAULT NULL COMMENT '汇报标题',
  `summary` text NULL COMMENT '工作总结',
  `plan` text NULL COMMENT '工作计划补充说明',
  `problem` text NULL COMMENT '问题与协调事项',
  `work_items` longtext NULL COMMENT '已完成工作项',
  `plan_items` longtext NULL COMMENT '工作计划项',
  `file_urls` longtext NULL COMMENT '附件地址列表',
  `remark` varchar(1000) DEFAULT NULL COMMENT '备注',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  KEY `work_report_idx_no` (`tenant_id`, `no`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 工作汇报';

DROP TABLE IF EXISTS `oa_note_category`;
CREATE TABLE `oa_note_category` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '目录编号',
  `user_id` bigint DEFAULT NULL COMMENT '用户编号',
  `name` varchar(255) DEFAULT NULL COMMENT '目录名称',
  `sort` int NOT NULL DEFAULT 0 COMMENT '显示顺序',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 笔记目录';

DROP TABLE IF EXISTS `oa_note`;
CREATE TABLE `oa_note` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '笔记编号',
  `category_id` bigint DEFAULT NULL COMMENT '目录编号',
  `type` tinyint DEFAULT NULL COMMENT '笔记类型',
  `priority` tinyint DEFAULT NULL COMMENT '优先级',
  `title` varchar(255) DEFAULT NULL COMMENT '标题',
  `content` longtext NULL COMMENT '内容',
  `favorite` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否收藏',
  `file_urls` longtext NULL COMMENT '附件地址列表',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 笔记';

DROP TABLE IF EXISTS `oa_note_receiver`;
CREATE TABLE `oa_note_receiver` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '持有关系编号',
  `note_id` bigint DEFAULT NULL COMMENT '笔记编号',
  `user_id` bigint DEFAULT NULL COMMENT '持有人用户编号，包含创建人和共享接收人',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  KEY `idx_note_id_user_id` (`note_id`, `user_id`, `deleted`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 笔记持有关系';

DROP TABLE IF EXISTS `oa_contact_category`;
CREATE TABLE `oa_contact_category` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '分类编号',
  `user_id` bigint DEFAULT NULL COMMENT '用户编号',
  `name` varchar(50) DEFAULT NULL COMMENT '分类名称',
  `sort` int NOT NULL DEFAULT 0 COMMENT '显示顺序',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 联系人分类';

DROP TABLE IF EXISTS `oa_contact`;
CREATE TABLE `oa_contact` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '联系人编号',
  `category_id` bigint DEFAULT NULL COMMENT '分类编号',
  `name` varchar(50) DEFAULT NULL COMMENT '姓名',
  `pinyin` varchar(100) DEFAULT NULL COMMENT '姓名拼音',
  `sex` tinyint DEFAULT NULL COMMENT '性别',
  `mobile` varchar(20) DEFAULT NULL COMMENT '手机号码',
  `email` varchar(100) DEFAULT NULL COMMENT '邮箱',
  `address` varchar(255) DEFAULT NULL COMMENT '地址',
  `company_name` varchar(100) DEFAULT NULL COMMENT '公司名称',
  `company_phone` varchar(30) DEFAULT NULL COMMENT '公司电话',
  `avatar` varchar(512) DEFAULT NULL COMMENT '头像地址',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 外部联系人';

DROP TABLE IF EXISTS `oa_contact_share`;
CREATE TABLE `oa_contact_share` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '共享记录编号',
  `contact_id` bigint DEFAULT NULL COMMENT '联系人编号',
  `user_id` bigint DEFAULT NULL COMMENT '共享接收人用户编号',
  `category_id` bigint DEFAULT NULL COMMENT '接收人分类编号',
  `handle_status` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否已处理',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 联系人关联 DO，creator 为实际共享人，userId 为持有人';

DROP TABLE IF EXISTS `oa_task`;
CREATE TABLE `oa_task` (
  `publish_time` datetime DEFAULT NULL COMMENT '业务发布时间，新增及编辑任务时刷新',
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '任务编号',
  `type` tinyint DEFAULT NULL COMMENT '任务类型',
  `status` tinyint DEFAULT NULL COMMENT '总体状态',
  `title` varchar(255) DEFAULT NULL COMMENT '标题',
  `description` text NULL COMMENT '任务描述',
  `comment` varchar(1000) DEFAULT NULL COMMENT '任务评价',
  `start_time` datetime DEFAULT NULL COMMENT '开始时间',
  `end_time` datetime DEFAULT NULL COMMENT '结束时间',
  `top` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否置顶',
  `canceled` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否取消',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 任务';

DROP TABLE IF EXISTS `oa_task_receiver`;
CREATE TABLE `oa_task_receiver` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `task_id` bigint DEFAULT NULL COMMENT '任务编号',
  `user_id` bigint DEFAULT NULL COMMENT '接收人用户编号',
  `status` tinyint DEFAULT NULL COMMENT '任务状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 任务接收人';

DROP TABLE IF EXISTS `oa_task_log`;
CREATE TABLE `oa_task_log` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `task_id` bigint DEFAULT NULL COMMENT '任务编号',
  `user_id` bigint DEFAULT NULL COMMENT '反馈人用户编号',
  `status` tinyint DEFAULT NULL COMMENT '变更后的状态',
  `content` varchar(1000) DEFAULT NULL COMMENT '反馈内容',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 任务反馈日志';

DROP TABLE IF EXISTS `oa_announcement`;
CREATE TABLE `oa_announcement` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '公告编号',
  `type` tinyint DEFAULT NULL COMMENT '公告类型',
  `priority` tinyint DEFAULT NULL COMMENT '优先级',
  `title` varchar(255) DEFAULT NULL COMMENT '标题',
  `content` longtext NULL COMMENT '内容',
  `url` varchar(512) DEFAULT NULL COMMENT '相关链接',
  `top` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否置顶',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 公告';

DROP TABLE IF EXISTS `oa_announcement_receiver`;
CREATE TABLE `oa_announcement_receiver` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '接收关系编号',
  `announcement_id` bigint DEFAULT NULL COMMENT '公告编号',
  `receiver_user_id` bigint DEFAULT NULL COMMENT '接收人用户编号',
  `read_status` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否已读',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  KEY `announcement_receiver_idx_announcement_id_receiver_user_id` (`announcement_id`, `receiver_user_id`, `deleted`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 公告接收关系';

DROP TABLE IF EXISTS `oa_discussion`;
CREATE TABLE `oa_discussion` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '讨论编号',
  `user_id` bigint DEFAULT NULL COMMENT '发布人用户编号',
  `type` tinyint DEFAULT NULL COMMENT '类型',
  `title` varchar(255) DEFAULT NULL COMMENT '标题',
  `content` longtext NULL COMMENT '内容',
  `file_urls` longtext NULL COMMENT '附件地址列表',
  `visit_count` int NOT NULL DEFAULT 0 COMMENT '访问次数',
  `vote_multiple` bit(1) DEFAULT NULL COMMENT '是否允许多选投票',
  `vote_start_time` datetime DEFAULT NULL COMMENT '投票开始时间',
  `vote_end_time` datetime DEFAULT NULL COMMENT '投票结束时间',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 讨论';

DROP TABLE IF EXISTS `oa_discussion_reply`;
CREATE TABLE `oa_discussion_reply` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '回复编号',
  `discussion_id` bigint DEFAULT NULL COMMENT '讨论编号',
  `user_id` bigint DEFAULT NULL COMMENT '回复人用户编号',
  `parent_id` bigint NOT NULL DEFAULT 0 COMMENT '父回复编号',
  `reply_user_id` bigint DEFAULT NULL COMMENT '被回复人用户编号',
  `content` longtext NULL COMMENT '回复内容',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 讨论回复';

DROP TABLE IF EXISTS `oa_discussion_like`;
CREATE TABLE `oa_discussion_like` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '点赞记录编号',
  `discussion_id` bigint DEFAULT NULL COMMENT '讨论编号',
  `reply_id` bigint DEFAULT NULL COMMENT '回复编号',
  `user_id` bigint DEFAULT NULL COMMENT '点赞人用户编号',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 讨论点赞';

DROP TABLE IF EXISTS `oa_vote_option`;
CREATE TABLE `oa_vote_option` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '投票选项编号',
  `discussion_id` bigint DEFAULT NULL COMMENT '讨论编号',
  `title` varchar(200) DEFAULT NULL COMMENT '选项标题',
  `color` varchar(20) DEFAULT NULL COMMENT '选项颜色',
  `sort` int NOT NULL DEFAULT 0 COMMENT '显示顺序',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 投票选项';

DROP TABLE IF EXISTS `oa_vote_record`;
CREATE TABLE `oa_vote_record` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '投票记录编号',
  `discussion_id` bigint DEFAULT NULL COMMENT '讨论编号',
  `option_id` bigint DEFAULT NULL COMMENT '投票选项编号',
  `user_id` bigint DEFAULT NULL COMMENT '投票人用户编号',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  KEY `vote_record_idx_option_id_user_id` (`option_id`, `user_id`, `deleted`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 投票记录';

DROP TABLE IF EXISTS `oa_mail_provider`;
CREATE TABLE `oa_mail_provider` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '服务配置编号',
  `name` varchar(255) DEFAULT NULL COMMENT '名称',
  `imap` json NULL COMMENT 'IMAP 连接配置',
  `smtp` json NULL COMMENT 'SMTP 连接配置',
  `status` tinyint DEFAULT NULL COMMENT '状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 企业邮箱服务配置';

DROP TABLE IF EXISTS `oa_seal`;
CREATE TABLE `oa_seal` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `dept_id` bigint DEFAULT NULL COMMENT '所属部门编号',
  `no` varchar(64) DEFAULT NULL COMMENT '印章编号',
  `name` varchar(128) DEFAULT NULL COMMENT '印章名称',
  `type` int DEFAULT NULL COMMENT '印章类型',
  `category` int DEFAULT NULL COMMENT '印章分类',
  `keeper_user_id` bigint DEFAULT NULL COMMENT '保管人用户编号',
  `keeper_dept_id` bigint DEFAULT NULL COMMENT '保管部门编号',
  `status` int NOT NULL DEFAULT 0 COMMENT '印章台账状态',
  `purchase_time` datetime DEFAULT NULL COMMENT '购买时间',
  `enable_time` datetime DEFAULT NULL COMMENT '启用时间',
  `disable_time` datetime DEFAULT NULL COMMENT '停用时间',
  `pic_url` text NULL COMMENT '印章照片地址',
  `sort` int NOT NULL DEFAULT 0 COMMENT '显示顺序',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  KEY `seal_idx_no` (`tenant_id`, `no`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 印章';

DROP TABLE IF EXISTS `oa_seal_apply`;
CREATE TABLE `oa_seal_apply` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `no` varchar(64) DEFAULT NULL COMMENT '申请单号',
  `user_id` bigint DEFAULT NULL COMMENT '申请人用户编号',
  `dept_id` bigint DEFAULT NULL COMMENT '申请部门编号',
  `seal_id` bigint DEFAULT NULL COMMENT '印章编号',
  `seal_no` varchar(64) DEFAULT NULL COMMENT '印章编号快照',
  `seal_name` varchar(128) DEFAULT NULL COMMENT '印章名称快照',
  `seal_type` tinyint DEFAULT NULL COMMENT '印章类型快照',
  `keeper_dept_id` bigint DEFAULT NULL COMMENT '保管部门编号快照',
  `keeper_user_id` bigint DEFAULT NULL COMMENT '保管人用户编号快照',
  `reason` varchar(500) DEFAULT NULL COMMENT '用印事由',
  `type` tinyint DEFAULT NULL COMMENT '用印类型',
  `mode` tinyint DEFAULT NULL COMMENT '用印方式',
  `document_title` varchar(255) DEFAULT NULL COMMENT '文件标题',
  `document_type` varchar(64) DEFAULT NULL COMMENT '文件类型',
  `document_count` int DEFAULT NULL COMMENT '文件份数',
  `contract_price` decimal(18,2) DEFAULT NULL COMMENT '合同金额',
  `contract_party` varchar(255) DEFAULT NULL COMMENT '合同对方',
  `expected_use_time` datetime DEFAULT NULL COMMENT '预计用印时间',
  `actual_use_time` datetime DEFAULT NULL COMMENT '实际用印时间',
  `expected_return_time` datetime DEFAULT NULL COMMENT '预计归还时间',
  `actual_return_time` datetime DEFAULT NULL COMMENT '实际归还时间',
  `use_status` tinyint NOT NULL DEFAULT 0 COMMENT '用印业务状态',
  `status` tinyint NOT NULL DEFAULT -1 COMMENT '审批状态，取 BPM 流程实例状态',
  `process_instance_id` varchar(64) DEFAULT NULL COMMENT 'BPM 流程实例编号',
  `urgent` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否紧急',
  `file_urls` longtext NULL COMMENT '附件地址列表',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  KEY `seal_apply_idx_no` (`tenant_id`, `no`),
  KEY `seal_apply_idx_process_instance` (`tenant_id`, `process_instance_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 用印申请';

DROP TABLE IF EXISTS `oa_mail_account`;
CREATE TABLE `oa_mail_account` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '账号编号',
  `provider_id` bigint DEFAULT NULL COMMENT '服务配置编号',
  `mail` varchar(255) DEFAULT NULL COMMENT '邮箱地址',
  `username` varchar(255) DEFAULT NULL COMMENT '登录用户名',
  `password` text NULL COMMENT '密码或授权码',
  `default_status` bit(1) DEFAULT NULL COMMENT '是否默认发件账号',
  `status` tinyint DEFAULT NULL COMMENT '状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 企业邮箱账号';

DROP TABLE IF EXISTS `oa_mail_folder`;
CREATE TABLE `oa_mail_folder` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `account_id` bigint DEFAULT NULL COMMENT '邮箱账号编号',
  `name` varchar(255) DEFAULT NULL COMMENT '远端文件夹完整名称',
  `type` varchar(20) DEFAULT NULL COMMENT '文件夹类型',
  `uid_validity` bigint DEFAULT NULL COMMENT '远端文件夹 UID 有效期',
  `sync_time` datetime DEFAULT NULL COMMENT '最近完整同步时间',
  `available` bit(1) NOT NULL DEFAULT b'1' COMMENT '远端文件夹是否可用',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  KEY `mail_folder_idx_account_folder` (`tenant_id`, `account_id`, `name`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '企业邮箱文件夹';

DROP TABLE IF EXISTS `oa_mail_message`;
CREATE TABLE `oa_mail_message` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `account_id` bigint DEFAULT NULL COMMENT '邮箱账号编号',
  `folder_id` bigint DEFAULT NULL COMMENT '文件夹编号',
  `uid_validity` bigint DEFAULT NULL COMMENT '远端文件夹 UID 有效期',
  `uid` bigint DEFAULT NULL COMMENT '远端邮件 UID',
  `subject` longtext NULL COMMENT '邮件主题',
  `content` longtext NULL COMMENT '经安全过滤的正文缓存',
  `reply_tos` longtext NULL COMMENT '回复地址',
  `attachments` longtext NULL COMMENT '附件目录缓存，附件文件仍从远端读取',
  `sender` text NULL COMMENT '发件人',
  `recipients` longtext NULL COMMENT '收件人',
  `ccs` longtext NULL COMMENT '抄送人',
  `receive_time` datetime DEFAULT NULL COMMENT '接收时间',
  `read_status` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否已读',
  `has_attach` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否有附件',
  `size` int DEFAULT NULL COMMENT '邮件大小（字节）',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = '企业邮箱邮件索引';

DROP TABLE IF EXISTS `oa_file_node`;
CREATE TABLE `oa_file_node` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `parent_id` bigint NOT NULL DEFAULT 0 COMMENT '父目录编号，根目录为 PARENT_ID_ROOT',
  `type` tinyint DEFAULT NULL COMMENT '节点类型',
  `name` varchar(255) DEFAULT NULL COMMENT '节点名称',
  `extension` varchar(64) DEFAULT NULL COMMENT '扩展名',
  `category` tinyint DEFAULT NULL COMMENT '文件分类',
  `size` bigint DEFAULT 0 COMMENT '文件大小，单位字节',
  `url` text NULL COMMENT '文件访问地址',
  `dept_id` bigint DEFAULT NULL COMMENT '所属部门编号',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '节点状态，区分正常节点与回收站节点',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 云盘文件节点';

DROP TABLE IF EXISTS `oa_file_permission`;
CREATE TABLE `oa_file_permission` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `node_id` bigint DEFAULT NULL COMMENT '共享节点编号',
  `subject_type` tinyint DEFAULT NULL COMMENT '共享主体类型',
  `subject_id` bigint DEFAULT NULL COMMENT '共享主体编号',
  `level` tinyint DEFAULT NULL COMMENT '共享权限级别',
  `inherit` bit(1) DEFAULT NULL COMMENT '是否继承到子目录',
  `expire_time` datetime DEFAULT NULL COMMENT '权限到期时间',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 云盘共享权限';

DROP TABLE IF EXISTS `oa_file_favorite`;
CREATE TABLE `oa_file_favorite` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `node_id` bigint DEFAULT NULL COMMENT '收藏节点编号',
  `user_id` bigint DEFAULT NULL COMMENT '收藏用户编号',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 云盘收藏';

DROP TABLE IF EXISTS `oa_vehicle`;
CREATE TABLE `oa_vehicle` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `no` varchar(32) DEFAULT NULL COMMENT '车牌号',
  `name` varchar(128) DEFAULT NULL COMMENT '车辆名称',
  `type` varchar(64) DEFAULT NULL COMMENT '车型',
  `category` varchar(64) DEFAULT NULL COMMENT '车辆分类',
  `brand_model` varchar(128) DEFAULT NULL COMMENT '品牌型号',
  `seat_count` int DEFAULT NULL COMMENT '座位数',
  `bare_price` decimal(18,2) NOT NULL DEFAULT 0 COMMENT '裸车价格（元）',
  `compulsory_insurance_expire_time` datetime DEFAULT NULL COMMENT '交强险到期时间',
  `commercial_insurance_expire_time` datetime DEFAULT NULL COMMENT '商业险到期时间',
  `inspection_expire_time` datetime DEFAULT NULL COMMENT '年检到期时间',
  `pic_url` text NULL COMMENT '车辆照片 URL',
  `dept_id` bigint DEFAULT NULL COMMENT '所属部门编号',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '车辆台账状态',
  `sort` int NOT NULL DEFAULT 0 COMMENT '显示顺序',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  KEY `vehicle_idx_no` (`tenant_id`, `no`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 车辆';

DROP TABLE IF EXISTS `oa_vehicle_return`;
CREATE TABLE `oa_vehicle_return` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `no` varchar(64) DEFAULT NULL COMMENT '还车申请单号',
  `apply_id` bigint DEFAULT NULL COMMENT '用车申请编号',
  `vehicle_id` bigint DEFAULT NULL COMMENT '车辆编号，从用车申请生成',
  `user_id` bigint DEFAULT NULL COMMENT '申请人用户编号',
  `dept_id` bigint DEFAULT NULL COMMENT '申请部门编号',
  `actual_start_time` datetime DEFAULT NULL COMMENT '实际出车时间',
  `start_location` varchar(255) DEFAULT NULL COMMENT '实际出车地点',
  `reason` varchar(500) DEFAULT NULL COMMENT '用车事由',
  `passenger` varchar(500) DEFAULT NULL COMMENT '随行人',
  `actual_return_time` datetime DEFAULT NULL COMMENT '实际回车时间',
  `return_location` varchar(255) DEFAULT NULL COMMENT '实际回车地点',
  `status` tinyint NOT NULL DEFAULT -1 COMMENT '审批状态',
  `process_instance_id` varchar(64) DEFAULT NULL COMMENT 'BPM 流程实例编号',
  `file_urls` longtext NULL COMMENT '附件地址列表',
  `remark` varchar(500) DEFAULT NULL COMMENT '还车说明',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  KEY `vehicle_return_idx_process_instance` (`tenant_id`, `process_instance_id`),
  KEY `vehicle_return_idx_no` (`tenant_id`, `no`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 还车申请';

DROP TABLE IF EXISTS `oa_vehicle_apply`;
CREATE TABLE `oa_vehicle_apply` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `no` varchar(64) DEFAULT NULL COMMENT '用车申请单号',
  `vehicle_id` bigint DEFAULT NULL COMMENT '车辆编号',
  `vehicle_no` varchar(32) DEFAULT NULL COMMENT '车牌号快照',
  `user_id` bigint DEFAULT NULL COMMENT '申请人用户编号',
  `dept_id` bigint DEFAULT NULL COMMENT '申请部门编号',
  `start_time` datetime DEFAULT NULL COMMENT '预计出车时间',
  `end_time` datetime DEFAULT NULL COMMENT '预计回车时间',
  `start_location` varchar(255) DEFAULT NULL COMMENT '出车地点',
  `end_location` varchar(255) DEFAULT NULL COMMENT '预计回车地点',
  `reason` varchar(500) DEFAULT NULL COMMENT '用车事由',
  `passenger` varchar(500) DEFAULT NULL COMMENT '随行人',
  `status` tinyint NOT NULL DEFAULT -1 COMMENT '审批状态',
  `return_status` tinyint NOT NULL DEFAULT 0 COMMENT '还车业务状态',
  `process_instance_id` varchar(64) DEFAULT NULL COMMENT 'BPM 流程实例编号',
  `file_urls` longtext NULL COMMENT '附件地址列表',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  KEY `vehicle_apply_idx_no` (`tenant_id`, `no`),
  KEY `vehicle_apply_idx_process_instance` (`tenant_id`, `process_instance_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 用车申请';

DROP TABLE IF EXISTS `oa_supply_item`;
CREATE TABLE `oa_supply_item` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `dept_id` bigint DEFAULT NULL COMMENT '所属部门编号',
  `name` varchar(128) DEFAULT NULL COMMENT '物品名称',
  `no` varchar(64) DEFAULT NULL COMMENT '物品编码',
  `category` int DEFAULT NULL COMMENT '类别',
  `manage_type` int DEFAULT NULL COMMENT '管理类型',
  `model` varchar(128) DEFAULT NULL COMMENT '规格型号',
  `unit` varchar(32) DEFAULT NULL COMMENT '计量单位',
  `reference_price` decimal(18,2) DEFAULT NULL COMMENT '参考单价',
  `stock_quantity` int NOT NULL DEFAULT 0 COMMENT '库存数量',
  `min_stock_quantity` int NOT NULL DEFAULT 0 COMMENT '最低库存预警',
  `pic_url` text NULL COMMENT '物品图片 URL',
  `status` int NOT NULL DEFAULT 0 COMMENT '状态',
  `sort` int NOT NULL DEFAULT 0 COMMENT '显示顺序',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  KEY `supply_item_idx_no` (`tenant_id`, `no`, `deleted`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 办公用品';

DROP TABLE IF EXISTS `oa_supply_apply`;
CREATE TABLE `oa_supply_apply` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `no` varchar(64) DEFAULT NULL COMMENT '申请单号',
  `dept_id` bigint DEFAULT NULL COMMENT '申请部门编号',
  `apply_time` datetime DEFAULT NULL COMMENT '领用日期',
  `use_type` int DEFAULT NULL COMMENT '使用类型',
  `pickup_method` int DEFAULT NULL COMMENT '领取方式',
  `reason` varchar(500) DEFAULT NULL COMMENT '申请事由',
  `status` int NOT NULL DEFAULT -1 COMMENT '审批状态',
  `process_instance_id` varchar(64) DEFAULT NULL COMMENT 'BPM 流程实例编号',
  `file_urls` longtext NULL COMMENT '附件地址列表',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  KEY `supply_apply_idx_no` (`tenant_id`, `no`, `deleted`),
  KEY `supply_apply_idx_creator` (`tenant_id`, `creator`, `deleted`, `id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 用品领用申请';

DROP TABLE IF EXISTS `oa_supply_apply_item`;
CREATE TABLE `oa_supply_apply_item` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `apply_id` bigint DEFAULT NULL COMMENT '领用申请编号',
  `item_id` bigint DEFAULT NULL COMMENT '办公用品编号',
  `item_name` varchar(128) DEFAULT NULL COMMENT '物品名称快照',
  `model` varchar(128) DEFAULT NULL COMMENT '规格型号快照',
  `unit` varchar(32) DEFAULT NULL COMMENT '计量单位快照',
  `manage_type` int DEFAULT NULL COMMENT '管理类型快照',
  `apply_quantity` int DEFAULT NULL COMMENT '申请数量',
  `issued_quantity` int NOT NULL DEFAULT 0 COMMENT '实发数量',
  `returned_quantity` int NOT NULL DEFAULT 0 COMMENT '累计归还数量',
  `status` int NOT NULL DEFAULT -1 COMMENT '明细状态',
  `issue_user_id` bigint DEFAULT NULL COMMENT '发放人用户编号',
  `issue_time` datetime DEFAULT NULL COMMENT '发放时间',
  `issue_remark` varchar(500) DEFAULT NULL COMMENT '发放备注',
  `return_remark` varchar(500) DEFAULT NULL COMMENT '归还备注',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  KEY `supply_apply_item_idx_apply_id` (`tenant_id`, `apply_id`, `deleted`, `id`),
  KEY `supply_apply_item_idx_item_id` (`tenant_id`, `item_id`, `deleted`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 用品申请明细';

DROP TABLE IF EXISTS `oa_meeting_room`;
CREATE TABLE `oa_meeting_room` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(100) DEFAULT NULL COMMENT '会议室名称',
  `location` varchar(255) DEFAULT NULL COMMENT '会议室位置',
  `type` tinyint DEFAULT NULL COMMENT '会议室类型',
  `manager_user_id` bigint DEFAULT NULL COMMENT '负责人用户编号',
  `status` tinyint DEFAULT NULL COMMENT '可用状态',
  `pic_url` varchar(1024) DEFAULT NULL COMMENT '会议室图片 URL',
  `seat_count` int DEFAULT NULL COMMENT '坐席数',
  `equipments` longtext NULL COMMENT '设备列表',
  `allow_booking` bit(1) DEFAULT NULL COMMENT '是否允许预定',
  `need_approval` bit(1) DEFAULT NULL COMMENT '预定是否需要审批',
  `booking_scope` tinyint DEFAULT NULL COMMENT '可预定范围',
  `booking_user_ids` longtext NULL COMMENT '可预定用户编号列表',
  `sort` int DEFAULT NULL COMMENT '显示顺序',
  `remark` varchar(200) DEFAULT NULL COMMENT '备注',
  `file_urls` longtext NULL COMMENT '附件地址列表',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 会议室';

DROP TABLE IF EXISTS `oa_meeting_room_booking`;
CREATE TABLE `oa_meeting_room_booking` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `no` varchar(64) DEFAULT NULL COMMENT '预定申请单号',
  `room_id` bigint DEFAULT NULL COMMENT '会议室编号',
  `title` varchar(200) DEFAULT NULL COMMENT '会议主题',
  `start_time` datetime DEFAULT NULL COMMENT '会议开始时间',
  `end_time` datetime DEFAULT NULL COMMENT '会议结束时间',
  `moderator_user_id` bigint DEFAULT NULL COMMENT '主持人用户编号',
  `attendee_user_ids` longtext NULL COMMENT '参会用户编号列表',
  `reminder_type` tinyint DEFAULT NULL COMMENT '会议提醒类型',
  `reminded` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否已发送会议开始提醒',
  `description` varchar(500) DEFAULT NULL COMMENT '会议说明',
  `dept_id` bigint DEFAULT NULL COMMENT '申请部门编号',
  `status` tinyint DEFAULT NULL COMMENT '审批状态',
  `process_instance_id` varchar(64) DEFAULT NULL COMMENT 'BPM 流程实例编号',
  `need_approval` bit(1) DEFAULT NULL COMMENT '提交时是否需要审批',
  `use_status` tinyint DEFAULT NULL COMMENT '使用状态',
  `remark` varchar(500) DEFAULT NULL COMMENT '申请备注',
  `file_urls` longtext NULL COMMENT '附件地址列表',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  KEY `meeting_room_booking_idx_no` (`tenant_id`, `no`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 会议室预定';

DROP TABLE IF EXISTS `oa_reimbursement`;
CREATE TABLE `oa_reimbursement` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `title` varchar(255) DEFAULT NULL COMMENT '申请标题',
  `urgency` int DEFAULT NULL COMMENT '紧急程度',
  `reason` text NULL COMMENT '申请原因',
  `witness_user_id` bigint DEFAULT NULL COMMENT '证明人用户编号',
  `customer_name` varchar(255) DEFAULT NULL COMMENT '相关客户名称',
  `payment_method` int DEFAULT NULL COMMENT '报销方式',
  `invoice_count` int DEFAULT NULL COMMENT '票据总数',
  `total_price` decimal(18,2) DEFAULT NULL COMMENT '报销总金额，单位：元',
  `status` int DEFAULT NULL COMMENT '审批状态，未开始表示尚未提交的草稿',
  `process_instance_id` varchar(255) DEFAULT NULL COMMENT 'BPM 流程实例编号',
  `items` text NULL COMMENT '报销明细',
  `file_urls` text NULL COMMENT '附件地址列表',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 费用报销';

DROP TABLE IF EXISTS `oa_overtime_apply`;
CREATE TABLE `oa_overtime_apply` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `title` varchar(255) DEFAULT NULL COMMENT '申请标题',
  `urgency` int DEFAULT NULL COMMENT '紧急程度',
  `type` int DEFAULT NULL COMMENT '加班类型',
  `start_time` datetime DEFAULT NULL COMMENT '加班开始时间',
  `end_time` datetime DEFAULT NULL COMMENT '加班结束时间',
  `days` decimal(10,1) DEFAULT NULL COMMENT '加班天数',
  `reason` text NULL COMMENT '申请原因',
  `status` int DEFAULT NULL COMMENT '审批状态，未开始表示尚未提交的草稿',
  `process_instance_id` varchar(255) DEFAULT NULL COMMENT 'BPM 流程实例编号',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 加班申请';

DROP TABLE IF EXISTS `oa_leave_apply`;
CREATE TABLE `oa_leave_apply` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `title` varchar(255) DEFAULT NULL COMMENT '申请标题',
  `urgency` int DEFAULT NULL COMMENT '紧急程度',
  `type` int DEFAULT NULL COMMENT '请假类型',
  `start_time` datetime DEFAULT NULL COMMENT '请假开始时间',
  `end_time` datetime DEFAULT NULL COMMENT '请假结束时间',
  `days` int DEFAULT NULL COMMENT '请假天数',
  `reason` text NULL COMMENT '申请原因',
  `status` int DEFAULT NULL COMMENT '审批状态，未开始表示尚未提交的草稿',
  `process_instance_id` varchar(255) DEFAULT NULL COMMENT 'BPM 流程实例编号',
  `file_urls` text NULL COMMENT '附件地址列表',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 请假申请';

DROP TABLE IF EXISTS `oa_regular_apply`;
CREATE TABLE `oa_regular_apply` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `title` varchar(255) DEFAULT NULL COMMENT '申请标题',
  `urgency` int DEFAULT NULL COMMENT '紧急程度',
  `start_time` datetime DEFAULT NULL COMMENT '试用开始时间',
  `end_time` datetime DEFAULT NULL COMMENT '试用结束时间',
  `days` int DEFAULT NULL COMMENT '试用天数',
  `experience` varchar(255) DEFAULT NULL COMMENT '试用期或实习期心得体会',
  `understanding` varchar(255) DEFAULT NULL COMMENT '对本岗位职责要求的理解',
  `growth` varchar(255) DEFAULT NULL COMMENT '试用期或实习期的成长',
  `deficiency` varchar(255) DEFAULT NULL COMMENT '目前存在的不足',
  `improvement` varchar(255) DEFAULT NULL COMMENT '本岗位工作改进计划',
  `suggestion` varchar(255) DEFAULT NULL COMMENT '对公司产品的意见及建议',
  `status` int DEFAULT NULL COMMENT '审批状态，未开始表示尚未提交的草稿',
  `process_instance_id` varchar(255) DEFAULT NULL COMMENT 'BPM 流程实例编号',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 转正申请';

DROP TABLE IF EXISTS `oa_resign_apply`;
CREATE TABLE `oa_resign_apply` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `title` varchar(255) DEFAULT NULL COMMENT '申请标题',
  `urgency` int DEFAULT NULL COMMENT '紧急程度',
  `reason` text NULL COMMENT '申请原因',
  `handover_user_id` bigint DEFAULT NULL COMMENT '工作交接人用户编号',
  `unfinished_work` text NULL COMMENT '未完成事宜',
  `has_pending_reimbursement` bit(1) DEFAULT NULL COMMENT '是否有未完成的费用报销',
  `suggestion` varchar(255) DEFAULT NULL COMMENT '申请人的意见及建议',
  `status` int DEFAULT NULL COMMENT '审批状态，未开始表示尚未提交的草稿',
  `process_instance_id` varchar(255) DEFAULT NULL COMMENT 'BPM 流程实例编号',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 离职申请';

DROP TABLE IF EXISTS `oa_official_doc_template`;
CREATE TABLE `oa_official_doc_template` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(128) DEFAULT NULL COMMENT '模板名称',
  `authority_name` varchar(255) DEFAULT NULL COMMENT '红头名称',
  `font_size` int DEFAULT NULL COMMENT '红头名称字号',
  `no_prefix` varchar(64) DEFAULT NULL COMMENT '发文字号前缀',
  `seal_pic_url` text NULL COMMENT '印章图片地址',
  `separator_type` int DEFAULT NULL COMMENT '分隔线类型',
  `status` int DEFAULT NULL COMMENT '状态',
  `sort` int DEFAULT NULL COMMENT '显示顺序',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 套红模板';

DROP TABLE IF EXISTS `oa_official_doc_send`;
CREATE TABLE `oa_official_doc_send` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `no` varchar(64) DEFAULT NULL COMMENT '单据编号',
  `template_id` bigint DEFAULT NULL COMMENT '套红模板编号',
  `title` varchar(255) DEFAULT NULL COMMENT '标题',
  `no_prefix` varchar(64) DEFAULT NULL COMMENT '发文字号前缀',
  `year` int DEFAULT NULL COMMENT '发文年度',
  `sequence` int DEFAULT NULL COMMENT '发文序号',
  `document_no` varchar(64) DEFAULT NULL COMMENT '公文文号',
  `secrecy_level` int DEFAULT NULL COMMENT '密级',
  `urgency_level` int DEFAULT NULL COMMENT '紧急程度',
  `disclosure_type` int DEFAULT NULL COMMENT '公开类别',
  `issue_time` datetime DEFAULT NULL COMMENT '发文时间',
  `send_dept_id` bigint DEFAULT NULL COMMENT '发文部门编号',
  `main_dept_ids` longtext NULL COMMENT '主送部门编号列表',
  `copy_dept_ids` longtext NULL COMMENT '抄送部门编号列表',
  `signer_user_id` bigint DEFAULT NULL COMMENT '签发人用户编号',
  `content` longtext NULL COMMENT '正文',
  `file_urls` longtext NULL COMMENT '附件地址列表',
  `formal_file_url` text NULL COMMENT '正式公文地址',
  `remark` varchar(500) DEFAULT NULL COMMENT '附注',
  `status` int DEFAULT NULL COMMENT '审批状态',
  `process_instance_id` varchar(64) DEFAULT NULL COMMENT 'BPM 流程实例编号',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 公文发文';

DROP TABLE IF EXISTS `oa_official_doc_receive`;
CREATE TABLE `oa_official_doc_receive` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `no` varchar(64) DEFAULT NULL COMMENT '单据编号',
  `send_id` bigint DEFAULT NULL COMMENT '来源发文编号',
  `receive_type` int DEFAULT NULL COMMENT '收文类型',
  `title` varchar(255) DEFAULT NULL COMMENT '标题',
  `document_no` varchar(64) DEFAULT NULL COMMENT '来文字号',
  `secrecy_level` int DEFAULT NULL COMMENT '密级',
  `urgency_level` int DEFAULT NULL COMMENT '紧急程度',
  `receive_time` datetime DEFAULT NULL COMMENT '收文时间',
  `receive_dept_id` bigint DEFAULT NULL COMMENT '收文部门编号',
  `handler_user_id` bigint DEFAULT NULL COMMENT '主办人用户编号',
  `instruction` text NULL COMMENT '领导批示',
  `result` longtext NULL COMMENT '办理结果',
  `deadline_time` datetime DEFAULT NULL COMMENT '办理期限',
  `summary` text NULL COMMENT '内容摘要',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `file_urls` longtext NULL COMMENT '附件地址列表',
  `formal_file_url` text NULL COMMENT '正式公文地址',
  `handle_status` int DEFAULT NULL COMMENT '办理状态',
  `status` int DEFAULT NULL COMMENT '审批状态',
  `process_instance_id` varchar(64) DEFAULT NULL COMMENT 'BPM 流程实例编号',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 公文收文';

DROP TABLE IF EXISTS `oa_travel_apply`;
CREATE TABLE `oa_travel_apply` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `no` varchar(64) DEFAULT NULL COMMENT '单据编号',
  `dept_id` bigint DEFAULT NULL COMMENT '申请部门编号',
  `reason` text NULL COMMENT '出差事由',
  `start_time` datetime DEFAULT NULL COMMENT '出差开始时间',
  `end_time` datetime DEFAULT NULL COMMENT '出差结束时间',
  `days` int DEFAULT NULL COMMENT '出差天数',
  `companion` varchar(500) DEFAULT NULL COMMENT '同行人',
  `estimated_price` decimal(18,2) DEFAULT NULL COMMENT '预计费用，单位：元',
  `reimburse_status` tinyint NOT NULL DEFAULT 0 COMMENT '是否已报销',
  `status` tinyint NOT NULL DEFAULT -1 COMMENT '审批状态',
  `process_instance_id` varchar(64) DEFAULT NULL COMMENT 'BPM 流程实例编号',
  `remark` text NULL COMMENT '备注',
  `items` text NULL COMMENT '行程明细',
  `file_urls` text NULL COMMENT '附件地址列表',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  KEY `travel_apply_idx_no` (`tenant_id`, `no`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 出差申请';

DROP TABLE IF EXISTS `oa_travel_reimbursement`;
CREATE TABLE `oa_travel_reimbursement` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `no` varchar(64) DEFAULT NULL COMMENT '单据编号',
  `dept_id` bigint DEFAULT NULL COMMENT '申请部门编号',
  `reason` text NULL COMMENT '出差事由',
  `start_time` datetime DEFAULT NULL COMMENT '出差开始时间',
  `end_time` datetime DEFAULT NULL COMMENT '出差结束时间',
  `days` int DEFAULT NULL COMMENT '出差天数',
  `travel_apply_id` bigint DEFAULT NULL COMMENT '关联出差申请编号',
  `total_price` decimal(18,2) DEFAULT NULL COMMENT '报销总金额，单位：元',
  `pay_status` tinyint NOT NULL DEFAULT 0 COMMENT '是否已支付',
  `status` tinyint NOT NULL DEFAULT -1 COMMENT '审批状态',
  `process_instance_id` varchar(64) DEFAULT NULL COMMENT 'BPM 流程实例编号',
  `remark` text NULL COMMENT '备注',
  `items` text NULL COMMENT '费用明细',
  `file_urls` text NULL COMMENT '附件地址列表',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  KEY `travel_reimbursement_idx_no` (`tenant_id`, `no`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'OA 出差报销';

SET FOREIGN_KEY_CHECKS = 1;
