-- yudao-module-im：17 张表
-- 由 scripts/db/generate_schema.py 从实体类与单元测试建表语句生成，请勿手工修改

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS `im_private_message`;
CREATE TABLE `im_private_message` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `client_message_id` varchar(64) DEFAULT NULL COMMENT '客户端消息编号，用于发送幂等',
  `sender_id` bigint NOT NULL COMMENT '发送人编号',
  `receiver_id` bigint DEFAULT NULL COMMENT '接收人编号',
  `type` smallint DEFAULT NULL COMMENT '消息类型',
  `content` text NULL COMMENT '消息内容，JSON 格式',
  `status` tinyint DEFAULT NULL COMMENT '消息状态',
  `receipt_status` tinyint NOT NULL DEFAULT 0 COMMENT '回执状态',
  `send_time` datetime DEFAULT NULL COMMENT '发送时间',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_im_private_message_sender_client` (`sender_id`, `client_message_id`, `tenant_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IM 私聊消息';

DROP TABLE IF EXISTS `im_group_message`;
CREATE TABLE `im_group_message` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `client_message_id` varchar(64) DEFAULT NULL COMMENT '客户端消息编号，用于发送幂等',
  `sender_id` bigint NOT NULL COMMENT '发送人编号',
  `group_id` bigint DEFAULT NULL COMMENT '群编号',
  `type` smallint DEFAULT NULL COMMENT '消息类型',
  `content` text NULL COMMENT '消息内容，JSON 格式',
  `status` tinyint DEFAULT NULL COMMENT '消息状态',
  `send_time` datetime DEFAULT NULL COMMENT '发送时间',
  `receiver_user_ids` text NULL COMMENT '定向接收用户编号列表，以逗号分隔',
  `at_user_ids` varchar(1024) DEFAULT NULL COMMENT '关联 getId()',
  `receipt_status` tinyint NOT NULL DEFAULT 0 COMMENT '回执状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_im_group_message_sender_client` (`sender_id`, `client_message_id`, `tenant_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IM 群聊消息';

DROP TABLE IF EXISTS `im_group`;
CREATE TABLE `im_group` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(64) DEFAULT NULL COMMENT '群名称',
  `owner_user_id` bigint DEFAULT NULL COMMENT '群主用户编号',
  `avatar` varchar(512) DEFAULT NULL COMMENT '群头像',
  `notice` text NULL COMMENT '群公告',
  `banned` bit(1) DEFAULT b'0' COMMENT '是否封禁',
  `banned_reason` varchar(512) DEFAULT NULL COMMENT '封禁原因',
  `banned_time` datetime DEFAULT NULL COMMENT '封禁时间',
  `status` tinyint DEFAULT NULL COMMENT '群状态',
  `dissolved_time` datetime DEFAULT NULL COMMENT '解散时间',
  `muted_all` bit(1) DEFAULT b'0' COMMENT '是否全群禁言',
  `join_approval` bit(1) NOT NULL DEFAULT b'0' COMMENT '进群是否需群主 / 管理员审批',
  `pinned_message_ids` varchar(1024) DEFAULT NULL COMMENT '群置顶消息编号列表',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IM 群信息';

DROP TABLE IF EXISTS `im_group_member`;
CREATE TABLE `im_group_member` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `group_id` bigint NOT NULL COMMENT '群编号',
  `user_id` bigint NOT NULL COMMENT '用户编号',
  `display_user_name` varchar(64) DEFAULT NULL COMMENT '组内显示名',
  `group_remark` varchar(64) DEFAULT NULL COMMENT '群备注',
  `silent` bit(1) DEFAULT b'0' COMMENT '是否免打扰',
  `status` tinyint DEFAULT NULL COMMENT '成员状态',
  `role` tinyint NOT NULL DEFAULT 3 COMMENT '成员角色',
  `join_time` datetime DEFAULT NULL COMMENT '入群时间',
  `add_source` tinyint DEFAULT NULL COMMENT '加入来源',
  `inviter_user_id` bigint DEFAULT NULL COMMENT '邀请人用户编号',
  `quit_time` datetime DEFAULT NULL COMMENT '退群时间',
  `mute_end_time` datetime DEFAULT NULL COMMENT '禁言到期时间',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_im_group_member` (`group_id`, `user_id`, `tenant_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IM 群成员';

DROP TABLE IF EXISTS `im_friend`;
CREATE TABLE `im_friend` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `user_id` bigint NOT NULL COMMENT '用户编号',
  `friend_user_id` bigint NOT NULL COMMENT '好友用户编号',
  `silent` bit(1) DEFAULT b'0' COMMENT '是否免打扰',
  `display_name` varchar(64) NOT NULL DEFAULT '' COMMENT '好友展示备注',
  `add_source` tinyint DEFAULT NULL COMMENT '添加来源',
  `pinned` bit(1) DEFAULT b'0' COMMENT '是否置顶联系人',
  `blocked` bit(1) DEFAULT b'0' COMMENT '是否拉黑（弱关联 friend，单边屏蔽对方私聊消息）',
  `status` tinyint DEFAULT NULL COMMENT '好友状态',
  `add_time` datetime DEFAULT NULL COMMENT '添加好友时间',
  `delete_time` datetime DEFAULT NULL COMMENT '删除好友时间',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_user_friend` (`user_id`, `friend_user_id`, `tenant_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IM 好友关系';

DROP TABLE IF EXISTS `im_friend_request`;
CREATE TABLE `im_friend_request` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `from_user_id` bigint NOT NULL COMMENT '发起方用户编号',
  `to_user_id` bigint NOT NULL COMMENT '接收方用户编号',
  `handle_result` tinyint NOT NULL DEFAULT 0 COMMENT '处理结果',
  `apply_content` varchar(255) DEFAULT NULL COMMENT '申请理由',
  `handle_content` varchar(255) DEFAULT NULL COMMENT '处理理由（接收方拒绝时可选填）',
  `display_name` varchar(64) DEFAULT NULL COMMENT '发起方对接收方的备注',
  `add_source` tinyint DEFAULT NULL COMMENT '添加来源',
  `handle_time` datetime DEFAULT NULL COMMENT '处理时间',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_im_friend_request` (`from_user_id`, `to_user_id`, `tenant_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IM 好友申请记录';

DROP TABLE IF EXISTS `im_group_request`;
CREATE TABLE `im_group_request` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `group_id` bigint NOT NULL COMMENT '群编号',
  `user_id` bigint NOT NULL COMMENT '申请人 / 被邀请人用户编号',
  `inviter_user_id` bigint DEFAULT NULL COMMENT '邀请人用户编号',
  `apply_content` varchar(255) DEFAULT NULL COMMENT '申请理由',
  `add_source` tinyint DEFAULT NULL COMMENT '加入来源',
  `handle_result` tinyint NOT NULL DEFAULT 0 COMMENT '处理结果',
  `handle_user_id` bigint DEFAULT NULL COMMENT '处理人用户编号（群主或管理员）',
  `handle_content` varchar(255) DEFAULT NULL COMMENT '处理理由（拒绝时可选填）',
  `handle_time` datetime DEFAULT NULL COMMENT '处理时间',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_im_group_request` (`group_id`, `user_id`, `tenant_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IM 加群申请记录';

DROP TABLE IF EXISTS `im_face_pack`;
CREATE TABLE `im_face_pack` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(64) DEFAULT NULL COMMENT '表情包名称',
  `icon` varchar(512) DEFAULT NULL COMMENT '表情包图标',
  `sort` int NOT NULL DEFAULT 0 COMMENT '排序',
  `status` tinyint DEFAULT NULL COMMENT '状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IM 表情包 DO（运营配置的系统表情包元数据）';

DROP TABLE IF EXISTS `im_face_pack_item`;
CREATE TABLE `im_face_pack_item` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `pack_id` bigint DEFAULT NULL COMMENT '所属表情包编号',
  `url` varchar(512) DEFAULT NULL COMMENT '表情图 URL',
  `name` varchar(64) DEFAULT NULL COMMENT '表情名（可选；如「狗头」「捂脸」）',
  `width` int NOT NULL DEFAULT 0 COMMENT '渲染宽度（像素）',
  `height` int NOT NULL DEFAULT 0 COMMENT '渲染高度（像素）',
  `sort` int NOT NULL DEFAULT 0 COMMENT '排序',
  `status` tinyint DEFAULT NULL COMMENT '状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IM 表情包项 DO（系统表情包内的单张表情图）';

DROP TABLE IF EXISTS `im_rtc_call`;
CREATE TABLE `im_rtc_call` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `room` varchar(64) DEFAULT NULL COMMENT '业务通话编号（UUID，同时作为 LiveKit 房间名）；唯一',
  `conversation_type` tinyint DEFAULT NULL COMMENT '会话类型',
  `media_type` tinyint DEFAULT NULL COMMENT '媒体类型',
  `inviter_user_id` bigint DEFAULT NULL COMMENT '发起人用户编号',
  `group_id` bigint DEFAULT NULL COMMENT '群编号；私聊为 NULL',
  `status` tinyint DEFAULT NULL COMMENT '通话状态',
  `end_reason` tinyint DEFAULT NULL COMMENT '结束原因；通话未结束时为 NULL',
  `start_time` datetime DEFAULT NULL COMMENT '发起时间',
  `accept_time` datetime DEFAULT NULL COMMENT '接通时间',
  `end_time` datetime DEFAULT NULL COMMENT '通话结束时间',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IM 通话记录 DO（房间级 / 主表）';

DROP TABLE IF EXISTS `im_rtc_participant`;
CREATE TABLE `im_rtc_participant` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `call_id` bigint DEFAULT NULL COMMENT '通话编号',
  `room` varchar(64) NOT NULL COMMENT '业务通话编号',
  `user_id` bigint NOT NULL COMMENT '参与者用户编号',
  `role` tinyint DEFAULT NULL COMMENT '参与角色',
  `status` tinyint DEFAULT NULL COMMENT '参与状态',
  `invite_time` datetime DEFAULT NULL COMMENT '被邀请时间；发起人取通话 startTime',
  `accept_time` datetime DEFAULT NULL COMMENT '接听时间；未接听 NULL',
  `leave_time` datetime DEFAULT NULL COMMENT '离开时间；离开、拒绝或振铃超时时写入，未写入为 NULL（通话结束时批量改为未应答的参与者不写）',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_im_rtc_participant_room_user` (`room`, `user_id`, `tenant_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IM 通话参与者 DO（用户级 / 明细表）';

DROP TABLE IF EXISTS `im_face_user_item`;
CREATE TABLE `im_face_user_item` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `user_id` bigint NOT NULL COMMENT '所属用户编号',
  `url` varchar(512) NOT NULL COMMENT '表情图 URL',
  `name` varchar(64) DEFAULT NULL COMMENT '表情名（可选）',
  `width` int NOT NULL DEFAULT 0 COMMENT '渲染宽度（像素）',
  `height` int NOT NULL DEFAULT 0 COMMENT '渲染高度（像素）',
  `sort` int NOT NULL DEFAULT 0 COMMENT '排序',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_im_face_user_item_user_url_deleted` (`user_id`, `url`, `deleted`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IM 用户私有表情 DO（个人表情包，对照微信「我的表情」）';

DROP TABLE IF EXISTS `im_channel`;
CREATE TABLE `im_channel` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `code` varchar(64) DEFAULT NULL COMMENT '频道业务码',
  `name` varchar(64) DEFAULT NULL COMMENT '频道名称',
  `avatar` varchar(512) DEFAULT NULL COMMENT '频道头像',
  `sort` int NOT NULL DEFAULT 0 COMMENT '排序',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IM 频道';

DROP TABLE IF EXISTS `im_channel_material`;
CREATE TABLE `im_channel_material` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `channel_id` bigint DEFAULT NULL COMMENT '频道编号',
  `type` tinyint DEFAULT NULL COMMENT '素材内容类型',
  `title` varchar(128) DEFAULT NULL COMMENT '标题',
  `cover_url` varchar(512) DEFAULT NULL COMMENT '封面图',
  `summary` varchar(255) DEFAULT NULL COMMENT '摘要',
  `content` longtext NULL COMMENT '富文本 HTML；在 CONTENT 使用',
  `url` varchar(512) DEFAULT NULL COMMENT '跳转链接；在 LINK 使用',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IM 频道素材';

DROP TABLE IF EXISTS `im_channel_message`;
CREATE TABLE `im_channel_message` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `channel_id` bigint DEFAULT NULL COMMENT '频道编号',
  `material_id` bigint DEFAULT NULL COMMENT '关联素材编号',
  `type` smallint DEFAULT NULL COMMENT '消息类型',
  `content` text NULL COMMENT '消息内容；推送时 payload 的 JSON 快照',
  `receiver_user_ids` text NULL COMMENT '接收人编号列表；为空表示全员',
  `send_time` datetime DEFAULT NULL COMMENT '发送时间',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IM 频道消息';

DROP TABLE IF EXISTS `im_conversation_read`;
CREATE TABLE `im_conversation_read` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `user_id` bigint NOT NULL COMMENT '用户编号',
  `conversation_type` tinyint NOT NULL COMMENT '会话类型',
  `target_id` bigint NOT NULL COMMENT '目标编号',
  `message_id` bigint DEFAULT NULL COMMENT '最大已读消息编号',
  `read_time` datetime DEFAULT NULL COMMENT '最近已读时间',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_im_conversation_read_user_target` (`user_id`, `conversation_type`, `target_id`, `tenant_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IM 会话读位置';

DROP TABLE IF EXISTS `im_sensitive_word`;
CREATE TABLE `im_sensitive_word` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '敏感词编号',
  `word` varchar(128) NOT NULL COMMENT '敏感词',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_im_sensitive_word` (`word`, `tenant_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IM 敏感词';

SET FOREIGN_KEY_CHECKS = 1;
