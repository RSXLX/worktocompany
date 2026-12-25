-- yudao-module-iot：20 张表
-- 由 scripts/db/generate_schema.py 从实体类与单元测试建表语句生成，请勿手工修改

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS `iot_scene_rule`;
CREATE TABLE `iot_scene_rule` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '场景联动编号',
  `name` varchar(255) NOT NULL DEFAULT '' COMMENT '场景联动名称',
  `description` varchar(500) DEFAULT NULL COMMENT '场景联动描述',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '场景联动状态',
  `triggers` longtext NULL COMMENT '场景定义配置',
  `actions` longtext NULL COMMENT '场景动作配置',
  `last_trigger_time` datetime DEFAULT NULL COMMENT '最后触发时间',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IoT 场景联动规则';

DROP TABLE IF EXISTS `iot_product`;
CREATE TABLE `iot_product` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '产品 ID',
  `name` varchar(255) NOT NULL DEFAULT '' COMMENT '产品名称',
  `product_key` varchar(100) NOT NULL DEFAULT '' COMMENT '产品标识',
  `product_secret` varchar(100) DEFAULT NULL COMMENT '产品密钥，用于一型一密动态注册',
  `register_enabled` bit(1) DEFAULT NULL COMMENT '是否开启动态注册',
  `icon` varchar(255) DEFAULT NULL COMMENT '产品图标',
  `pic_url` varchar(255) DEFAULT NULL COMMENT '产品图片',
  `protocol_type` varchar(100) DEFAULT NULL COMMENT '协议类型',
  `serialize_type` varchar(100) DEFAULT NULL COMMENT '序列化类型',
  `script_content` longtext NULL COMMENT '数据解析脚本（JS ES5），UTF-8 不超过 32KB',
  `script_enabled` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否启用数据解析脚本',
  `category_id` bigint DEFAULT NULL COMMENT '产品分类编号',
  `description` varchar(500) DEFAULT NULL COMMENT '产品描述',
  `data_format` tinyint NOT NULL DEFAULT 0,
  `device_type` tinyint NOT NULL DEFAULT 0 COMMENT '设备类型',
  `net_type` tinyint NOT NULL DEFAULT 0 COMMENT '联网方式',
  `validate_type` tinyint NOT NULL DEFAULT 0,
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '产品状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IoT 产品';

DROP TABLE IF EXISTS `iot_device`;
CREATE TABLE `iot_device` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '设备 ID，主键，自增',
  `device_name` varchar(255) NOT NULL DEFAULT '' COMMENT '设备名称，在产品内唯一，用于标识设备',
  `nickname` varchar(255) DEFAULT NULL COMMENT '设备备注名称',
  `serial_number` varchar(255) DEFAULT NULL COMMENT '设备序列号',
  `pic_url` varchar(255) DEFAULT NULL COMMENT '设备图片',
  `group_ids` varchar(255) DEFAULT NULL COMMENT '设备分组编号集合',
  `product_id` bigint DEFAULT NULL COMMENT '产品编号',
  `product_key` varchar(100) DEFAULT NULL COMMENT '产品标识',
  `device_type` tinyint DEFAULT NULL COMMENT '设备类型',
  `gateway_id` bigint DEFAULT NULL COMMENT '网关设备编号',
  `state` tinyint DEFAULT NULL COMMENT '设备状态',
  `online_time` datetime DEFAULT NULL COMMENT '最后上线时间',
  `offline_time` datetime DEFAULT NULL COMMENT '最后离线时间',
  `active_time` datetime DEFAULT NULL COMMENT '设备激活时间',
  `firmware_id` bigint DEFAULT NULL COMMENT '固件编号',
  `device_secret` varchar(100) DEFAULT NULL COMMENT '设备密钥，用于设备认证',
  `latitude` decimal(10,6) DEFAULT NULL COMMENT '设备位置的纬度',
  `longitude` decimal(10,6) DEFAULT NULL COMMENT '设备位置的经度',
  `config` text NULL COMMENT '设备配置',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IoT 设备';

DROP TABLE IF EXISTS `iot_thing_model`;
CREATE TABLE `iot_thing_model` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '物模型功能编号',
  `product_id` bigint DEFAULT NULL COMMENT '产品编号',
  `identifier` varchar(100) NOT NULL DEFAULT '' COMMENT '功能标识',
  `name` varchar(255) NOT NULL DEFAULT '' COMMENT '功能名称',
  `description` varchar(500) DEFAULT NULL COMMENT '功能描述',
  `type` tinyint NOT NULL DEFAULT 1 COMMENT '功能类型',
  `property` longtext NULL COMMENT '属性',
  `product_key` varchar(255) DEFAULT NULL COMMENT '产品标识',
  `event` longtext NULL COMMENT '事件',
  `service` longtext NULL COMMENT '服务',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IoT 产品物模型功能';

DROP TABLE IF EXISTS `iot_alert_config`;
CREATE TABLE `iot_alert_config` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '配置编号',
  `name` varchar(255) NOT NULL DEFAULT '' COMMENT '配置名称',
  `product_id` bigint DEFAULT NULL,
  `device_id` bigint DEFAULT NULL,
  `rule_id` bigint DEFAULT NULL,
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '配置状态',
  `description` varchar(512) DEFAULT NULL COMMENT '配置描述',
  `level` tinyint DEFAULT NULL COMMENT '告警级别',
  `scene_rule_ids` varchar(1024) DEFAULT NULL COMMENT '关联的场景联动规则编号数组',
  `receive_user_ids` varchar(1024) DEFAULT NULL COMMENT '接收的用户编号数组',
  `receive_types` varchar(1024) DEFAULT NULL COMMENT '接收的类型数组',
  `sms_template_code` varchar(64) DEFAULT NULL COMMENT '短信模板编号',
  `mail_template_code` varchar(64) DEFAULT NULL COMMENT '邮件模板编号',
  `notify_template_code` varchar(64) DEFAULT NULL COMMENT '站内信模板编号',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IoT 告警配置';

DROP TABLE IF EXISTS `iot_alert_record`;
CREATE TABLE `iot_alert_record` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '记录编号',
  `alert_config_id` bigint DEFAULT NULL,
  `alert_name` varchar(255) NOT NULL DEFAULT '',
  `product_id` bigint DEFAULT NULL COMMENT '产品编号',
  `device_id` bigint DEFAULT NULL COMMENT '设备编号',
  `rule_id` bigint DEFAULT NULL,
  `alert_data` text NULL,
  `alert_time` datetime DEFAULT NULL,
  `deal_status` tinyint NOT NULL DEFAULT 0,
  `deal_time` datetime DEFAULT NULL,
  `deal_user_id` bigint DEFAULT NULL,
  `deal_remark` varchar(500) DEFAULT NULL,
  `config_id` bigint DEFAULT NULL COMMENT '告警配置编号',
  `config_name` varchar(128) DEFAULT NULL COMMENT '告警名称',
  `config_level` tinyint DEFAULT NULL COMMENT '告警级别',
  `scene_rule_id` bigint DEFAULT NULL COMMENT '场景规则编号',
  `device_message` text NULL COMMENT '触发的设备消息',
  `process_status` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否处理',
  `process_remark` varchar(512) DEFAULT '' COMMENT '处理结果（备注）',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IoT 告警记录';

DROP TABLE IF EXISTS `iot_ota_firmware`;
CREATE TABLE `iot_ota_firmware` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '固件编号',
  `name` varchar(255) NOT NULL DEFAULT '' COMMENT '固件名称',
  `product_id` bigint DEFAULT NULL COMMENT '产品编号',
  `version` varchar(50) NOT NULL DEFAULT '' COMMENT '版本号',
  `description` varchar(500) DEFAULT NULL COMMENT '固件描述',
  `file_url` varchar(500) DEFAULT NULL COMMENT '固件文件 URL',
  `file_size` bigint NOT NULL DEFAULT 0 COMMENT '固件文件大小',
  `status` tinyint NOT NULL DEFAULT 0,
  `file_digest_algorithm` varchar(32) DEFAULT NULL COMMENT '固件文件签名算法',
  `file_digest_value` varchar(256) DEFAULT NULL COMMENT '固件文件签名结果',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IoT OTA 固件';

DROP TABLE IF EXISTS `iot_ota_task`;
CREATE TABLE `iot_ota_task` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '任务编号',
  `name` varchar(255) NOT NULL DEFAULT '' COMMENT '任务名称',
  `firmware_id` bigint DEFAULT NULL COMMENT '固件编号',
  `product_id` bigint DEFAULT NULL,
  `upgrade_type` tinyint NOT NULL DEFAULT 0,
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '任务状态',
  `description` varchar(1000) DEFAULT NULL COMMENT '任务描述',
  `device_scope` tinyint NOT NULL DEFAULT 0 COMMENT '设备升级范围',
  `device_total_count` int NOT NULL DEFAULT 0 COMMENT '设备总数量',
  `device_success_count` int NOT NULL DEFAULT 0 COMMENT '设备成功数量',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IoT OTA 升级任务';

DROP TABLE IF EXISTS `iot_ota_task_record`;
CREATE TABLE `iot_ota_task_record` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '升级记录编号',
  `firmware_id` bigint DEFAULT NULL COMMENT '固件编号',
  `task_id` bigint DEFAULT NULL COMMENT '任务编号',
  `device_id` bigint DEFAULT NULL COMMENT '设备编号',
  `from_firmware_id` bigint DEFAULT NULL COMMENT '来源的固件编号',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '升级状态',
  `progress` int NOT NULL DEFAULT 0 COMMENT '升级进度，百分比',
  `description` varchar(500) DEFAULT NULL COMMENT '升级进度描述',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IoT OTA 升级任务记录';

DROP TABLE IF EXISTS `iot_device_shadow`;
CREATE TABLE `iot_device_shadow` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '主键',
  `device_id` bigint NOT NULL COMMENT '设备编号',
  `product_id` bigint DEFAULT NULL COMMENT '产品编号',
  `product_key` varchar(64) NOT NULL DEFAULT '' COMMENT '产品标识',
  `device_name` varchar(255) NOT NULL DEFAULT '' COMMENT '设备名称',
  `reported` longtext NULL COMMENT '上报状态',
  `desired` longtext NULL COMMENT '期望状态',
  `metadata` longtext NULL COMMENT '元数据：{ desired: { key: { timestamp } }, reported: { ... } }',
  `version` bigint NOT NULL DEFAULT 0 COMMENT '版本号（乐观锁）',
  `shadow_time` bigint NOT NULL DEFAULT 0 COMMENT '文档最后更新时间（epoch 秒）',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_device_id` (`device_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IoT 设备影子';

DROP TABLE IF EXISTS `iot_data_rule`;
CREATE TABLE `iot_data_rule` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '数据流转规则编号',
  `name` varchar(128) DEFAULT NULL COMMENT '数据流转规则名称',
  `description` varchar(256) DEFAULT '' COMMENT '数据流转规则描述',
  `status` int DEFAULT NULL COMMENT '数据流转规则状态',
  `source_configs` longtext NULL COMMENT '数据源配置数组',
  `sink_ids` varchar(1024) DEFAULT NULL COMMENT '数据目的编号数组',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IoT 数据流转规则';

DROP TABLE IF EXISTS `iot_device_modbus_point`;
CREATE TABLE `iot_device_modbus_point` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '主键',
  `device_id` bigint DEFAULT NULL COMMENT '设备编号',
  `thing_model_id` bigint DEFAULT NULL COMMENT '物模型属性编号',
  `identifier` varchar(100) NOT NULL DEFAULT '' COMMENT '属性标识符',
  `name` varchar(255) NOT NULL DEFAULT '' COMMENT '属性名称',
  `function_code` int DEFAULT NULL COMMENT 'Modbus 功能码',
  `register_address` int DEFAULT NULL COMMENT '寄存器起始地址',
  `register_count` int DEFAULT NULL COMMENT '寄存器数量',
  `bit_index` int DEFAULT NULL COMMENT '位索引（0-15，0 为最低位）',
  `byte_order` varchar(32) DEFAULT NULL COMMENT '字节序',
  `raw_data_type` varchar(32) DEFAULT NULL COMMENT '原始数据类型',
  `scale` decimal(20,6) DEFAULT NULL COMMENT '缩放因子',
  `poll_interval` int DEFAULT NULL COMMENT '轮询间隔（毫秒）',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IoT 设备 Modbus 点位配置';

DROP TABLE IF EXISTS `iot_device_opc_ua_config`;
CREATE TABLE `iot_device_opc_ua_config` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '主键',
  `device_id` bigint DEFAULT NULL COMMENT '设备编号',
  `endpoint_url` varchar(255) NOT NULL DEFAULT '' COMMENT '端点地址，例如 opc.tcp://192.168.1.10:4840',
  `security_policy` varchar(32) NOT NULL DEFAULT '' COMMENT '安全策略',
  `security_mode` varchar(32) NOT NULL DEFAULT '' COMMENT '安全模式',
  `auth_type` tinyint DEFAULT NULL COMMENT '认证方式',
  `credential_alias` varchar(64) NOT NULL DEFAULT '' COMMENT '凭据别名：用户名认证时使用，对应网关本地配置的 credentials',
  `timeout` int NOT NULL DEFAULT 5000 COMMENT '请求超时时间，单位：毫秒',
  `retry_interval` int NOT NULL DEFAULT 10000 COMMENT '重试间隔，单位：毫秒',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IoT 设备 OPC UA 连接配置';

DROP TABLE IF EXISTS `iot_device_opc_ua_point`;
CREATE TABLE `iot_device_opc_ua_point` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '主键',
  `device_id` bigint DEFAULT NULL COMMENT '设备编号',
  `thing_model_id` bigint DEFAULT NULL COMMENT '物模型属性编号',
  `node_id` varchar(512) NOT NULL DEFAULT '' COMMENT 'NodeId，例如 nsu=urn:example;s=Temperature、ns=2;i=1001',
  `collect_mode` tinyint DEFAULT NULL COMMENT '采集方式',
  `collect_interval` int NOT NULL DEFAULT 1000 COMMENT '采集间隔，单位：毫秒（轮询周期，或订阅的发布、采样间隔）',
  `writable` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否可写：默认 false；为 true 时才允许 thing.property.set 写入该节点的 Value 属性（物模型属性还需要为读写）',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IoT 设备 OPC UA 点位配置';

DROP TABLE IF EXISTS `iot_opc_ua_server_config`;
CREATE TABLE `iot_opc_ua_server_config` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '主键',
  `name` varchar(64) NOT NULL DEFAULT '' COMMENT '配置名称：也作为 OPC UA 地址空间中的文件夹名称',
  `credential_alias` varchar(64) NOT NULL DEFAULT '' COMMENT '凭据别名：对应网关本地配置的 credentials；未删除的记录中全局唯一（跨租户，应用层校验）',
  `max_sessions` int NOT NULL DEFAULT 2 COMMENT '最大会话数：使用该凭据同时建立的会话上限',
  `max_subscriptions_per_session` int NOT NULL DEFAULT 5 COMMENT '每个会话的最大订阅数',
  `max_monitored_items_per_session` int NOT NULL DEFAULT 1000 COMMENT '每个会话的最大 MonitoredItem 数',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IoT OPC UA Server 配置';

DROP TABLE IF EXISTS `iot_opc_ua_server_node`;
CREATE TABLE `iot_opc_ua_server_node` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '主键',
  `config_id` bigint DEFAULT NULL COMMENT '配置编号',
  `device_id` bigint DEFAULT NULL COMMENT '设备编号',
  `thing_model_id` bigint DEFAULT NULL COMMENT '物模型编号：设备所属产品的属性',
  `browse_name` varchar(128) NOT NULL DEFAULT '' COMMENT '浏览名称：同一配置下唯一，网关据此生成 NodeId（ns=服务端命名空间;s=配置编号/浏览名称）',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IoT OPC UA Server 节点';

DROP TABLE IF EXISTS `iot_device_group`;
CREATE TABLE `iot_device_group` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '分组 ID',
  `name` varchar(100) DEFAULT NULL COMMENT '分组名字',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '分组状态',
  `description` varchar(1000) DEFAULT NULL COMMENT '分组描述',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IoT 设备分组';

DROP TABLE IF EXISTS `iot_device_modbus_config`;
CREATE TABLE `iot_device_modbus_config` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '主键',
  `device_id` bigint DEFAULT NULL COMMENT '设备编号',
  `product_id` bigint DEFAULT NULL COMMENT '产品编号',
  `ip` varchar(50) NOT NULL DEFAULT '' COMMENT 'Modbus 服务器 IP 地址',
  `port` int NOT NULL DEFAULT 502 COMMENT 'Modbus 服务器端口',
  `slave_id` int NOT NULL DEFAULT 1 COMMENT '从站地址',
  `timeout` int NOT NULL DEFAULT 3000 COMMENT '连接超时时间，单位：毫秒',
  `retry_interval` int NOT NULL DEFAULT 1000 COMMENT '重试间隔，单位：毫秒',
  `mode` tinyint NOT NULL DEFAULT 1 COMMENT '模式',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `frame_format` tinyint NOT NULL DEFAULT 1 COMMENT '数据帧格式',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IoT 设备 Modbus 连接配置';

DROP TABLE IF EXISTS `iot_product_category`;
CREATE TABLE `iot_product_category` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '分类 ID',
  `name` varchar(100) DEFAULT NULL COMMENT '分类名字',
  `sort` int DEFAULT NULL COMMENT '分类排序',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '分类状态',
  `description` varchar(1000) DEFAULT NULL COMMENT '分类描述',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IoT 产品分类';

DROP TABLE IF EXISTS `iot_data_sink`;
CREATE TABLE `iot_data_sink` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '数据流转目的编号',
  `name` varchar(128) DEFAULT NULL COMMENT '数据流转目的名称',
  `description` varchar(255) DEFAULT '' COMMENT '数据流转目的描述',
  `status` int DEFAULT NULL COMMENT '数据流转目的状态',
  `type` int DEFAULT NULL COMMENT '数据流转目的类型',
  `config` longtext NULL COMMENT '数据流转目的配置',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'IoT 数据流转目的';

SET FOREIGN_KEY_CHECKS = 1;
