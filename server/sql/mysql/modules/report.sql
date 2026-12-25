-- yudao-module-report：8 张表
-- 由 scripts/db/generate_schema.py 从实体类与单元测试建表语句生成，请勿手工修改

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS `report_go_view_project`;
CREATE TABLE `report_go_view_project` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号，数据库自增',
  `name` varchar(255) DEFAULT NULL COMMENT '项目名称',
  `pic_url` varchar(255) DEFAULT NULL COMMENT '预览图片 URL',
  `content` longtext NULL COMMENT '报表内容',
  `status` varchar(255) DEFAULT NULL COMMENT '发布状态',
  `remark` varchar(255) DEFAULT NULL COMMENT '项目备注',
  `creator` varchar(255) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(255) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'GoView 项目表';

DROP TABLE IF EXISTS `report_ureport_file`;
CREATE TABLE `report_ureport_file` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号，数据库自增',
  `name` varchar(128) DEFAULT NULL COMMENT '模板名称，不包含存储前缀',
  `content` longtext NULL COMMENT '模板内容，UReport2 的 XML 格式',
  `creator` varchar(255) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(255) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'UReport2 报表模板';

DROP TABLE IF EXISTS `report_aj_report`;
CREATE TABLE `report_aj_report` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `code` varchar(50) DEFAULT NULL COMMENT '报表编码，唯一，创建后不可修改',
  `name` varchar(100) DEFAULT NULL COMMENT '报表名称',
  `group_name` varchar(100) DEFAULT '' COMMENT '报表分组',
  `type` varchar(20) DEFAULT NULL COMMENT '报表类型',
  `pic_url` varchar(512) DEFAULT '' COMMENT '缩略图地址',
  `description` varchar(255) DEFAULT '' COMMENT '报表描述',
  `author` varchar(512) DEFAULT '' COMMENT '报表作者',
  `download_count` bigint NOT NULL DEFAULT 0 COMMENT '下载次数',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `view_scope` tinyint NOT NULL DEFAULT 0 COMMENT '可见范围',
  `view_user_ids` varchar(1024) DEFAULT NULL COMMENT '指定可见的用户编号；库里存为逗号分隔的字符串',
  `view_role_ids` varchar(1024) DEFAULT NULL COMMENT '指定可见的角色编号；库里存为逗号分隔的字符串',
  `set_codes` text NULL COMMENT '归属登记的数据集编码',
  `set_param` varchar(1024) DEFAULT NULL COMMENT '数据集默认查询参数 JSON，格式 {数据集编码: {参数名: 参数值}}；大屏、打印模板为空',
  `content` longtext NULL COMMENT '设计内容：Excel、Word、PDF 是各自的快照，大屏是 {dashboard, widgets}，打印模板是 {paper, template}；从未保存过时为 null',
  `version` int NOT NULL DEFAULT 0 COMMENT '版本号：修改基本信息、保存设计内容都校验它并加一（同一张报表只有这一个版本号）；下载次数加一不动它',
  `active_code` varchar(50) GENERATED ALWAYS AS (CASE WHEN `deleted` = b'0' THEN `code` ELSE NULL END) VIRTUAL COMMENT '计算列，供查询与唯一索引使用',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_report_aj_report_active_code` (`tenant_id`, `active_code`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AJ 报表';

DROP TABLE IF EXISTS `report_aj_data_set`;
CREATE TABLE `report_aj_data_set` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `code` varchar(50) DEFAULT NULL COMMENT '数据集编码，唯一，创建后不可修改',
  `name` varchar(100) DEFAULT NULL COMMENT '数据集名称',
  `description` varchar(255) DEFAULT '' COMMENT '数据集描述',
  `type` varchar(10) DEFAULT NULL COMMENT '数据集类型',
  `source_code` varchar(100) DEFAULT '' COMMENT '数据源编码，http 类型为空',
  `query` longtext NULL COMMENT '查询内容',
  `sample_result` longtext NULL COMMENT '结果样例 JSON，只保留第一行，用于设计器列出可选字段',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `cache_time` int NOT NULL DEFAULT 0 COMMENT '结果缓存时长，单位：秒；0 表示不缓存（默认）',
  `version` int NOT NULL DEFAULT 0 COMMENT '版本号，乐观锁',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AJ 数据集';

DROP TABLE IF EXISTS `report_aj_data_set_param`;
CREATE TABLE `report_aj_data_set_param` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `set_code` varchar(50) DEFAULT NULL COMMENT '数据集编码',
  `name` varchar(50) DEFAULT NULL COMMENT '参数名，对应 SQL 里的 ${参数名}，也是取数时 contextData 的键',
  `description` varchar(100) DEFAULT NULL COMMENT '参数描述',
  `type` varchar(255) DEFAULT NULL COMMENT '参数类型，例如 int',
  `sample_value` varchar(1080) DEFAULT NULL COMMENT '示例值，预览取数和设计器的默认参数值',
  `required` bit(1) NOT NULL DEFAULT b'1' COMMENT '是否必填',
  `validation_script` text NULL COMMENT '校验脚本（JS），返回 true 表示通过，也可以返回转换后的参数值',
  `sort` int NOT NULL DEFAULT 0 COMMENT '排序，升序',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AJ 数据集查询参数';

DROP TABLE IF EXISTS `report_aj_data_set_transform`;
CREATE TABLE `report_aj_data_set_transform` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `set_code` varchar(50) DEFAULT NULL COMMENT '数据集编码',
  `type` varchar(50) DEFAULT NULL COMMENT '转换类型',
  `transform_script` text NULL COMMENT '转换脚本，与 AJ-Report 的 transform_script 同名，数据集导入导出也用 transformScript 键。按 type 区分：',
  `stage` varchar(16) NOT NULL DEFAULT 'after' COMMENT '执行阶段：前置处理、后置转换；保存时空白按后置写入，旧数据由列默认值补为后置',
  `sort` int NOT NULL DEFAULT 0 COMMENT '排序，升序依次执行；前置、后置各自按排序执行',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AJ 数据集数据转换';

DROP TABLE IF EXISTS `report_aj_data_source`;
CREATE TABLE `report_aj_data_source` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `code` varchar(100) DEFAULT NULL COMMENT '数据源编码，唯一，创建后不可修改',
  `name` varchar(100) DEFAULT NULL COMMENT '数据源名称',
  `description` varchar(255) DEFAULT '' COMMENT '数据源描述',
  `type` varchar(50) DEFAULT NULL COMMENT '数据源类型',
  `config` text NULL COMMENT '连接配置 JSON',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `version` int NOT NULL DEFAULT 0 COMMENT '版本号，乐观锁',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AJ 数据源';

DROP TABLE IF EXISTS `report_aj_share`;
CREATE TABLE `report_aj_share` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `code` varchar(50) NOT NULL COMMENT '分享编码，唯一，系统生成',
  `valid_days` int DEFAULT NULL COMMENT '有效天数，0 表示永久',
  `expire_time` datetime DEFAULT NULL COMMENT '过期时间，永久分享为 2099-01-01',
  `token_seed` varchar(255) DEFAULT NULL COMMENT '访问令牌种子，随机生成，用于签发和校验匿名访问令牌',
  `url` varchar(100) DEFAULT NULL COMMENT '分享链接：应用内路径 /report/aj/share-link/{分享编码}，不含域名和前端部署路径',
  `password` varchar(10) DEFAULT NULL COMMENT '访问密码，为空表示不需要密码',
  `report_code` varchar(50) DEFAULT NULL COMMENT '报表编码',
  `report_type` varchar(20) DEFAULT NULL COMMENT '报表类型，创建分享时取自报表目录写入，之后不变',
  `report_name` varchar(100) DEFAULT NULL COMMENT '报表名称快照',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_report_aj_share_code` (`code`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AJ 报表分享';

SET FOREIGN_KEY_CHECKS = 1;
