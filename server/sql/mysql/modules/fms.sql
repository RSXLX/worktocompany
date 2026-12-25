-- yudao-module-fms：30 张表
-- 由 scripts/db/generate_schema.py 从实体类与单元测试建表语句生成，请勿手工修改

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS `fms_account_set`;
CREATE TABLE `fms_account_set` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `company_code` varchar(64) DEFAULT NULL COMMENT '公司编码',
  `company_name` varchar(255) DEFAULT NULL COMMENT '公司名称',
  `company_profile` varchar(500) DEFAULT NULL COMMENT '公司简介',
  `industry` varchar(255) DEFAULT NULL COMMENT '所在行业',
  `location` varchar(255) DEFAULT NULL COMMENT '所在地',
  `legal_representative` varchar(255) DEFAULT NULL COMMENT '法人代表',
  `legal_representative_id_number` varchar(255) DEFAULT NULL COMMENT '法人身份证号',
  `business_license_number` varchar(255) DEFAULT NULL COMMENT '营业执照号',
  `organization_code` varchar(255) DEFAULT NULL COMMENT '组织机构代码',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `contact_name` varchar(255) DEFAULT NULL COMMENT '联系人',
  `office_telephone` varchar(32) DEFAULT NULL COMMENT '办公电话',
  `mobile` varchar(32) DEFAULT NULL COMMENT '手机号码',
  `fax_number` varchar(32) DEFAULT NULL COMMENT '传真号码',
  `qq_number` varchar(255) DEFAULT NULL COMMENT 'QQ 号码',
  `email` varchar(255) DEFAULT NULL COMMENT '邮箱',
  `other_contact` varchar(255) DEFAULT NULL COMMENT '其他联系方式',
  `address` varchar(255) DEFAULT NULL COMMENT '详细地址',
  `currency_id` bigint DEFAULT NULL COMMENT '币种编号',
  `start_time` datetime DEFAULT NULL COMMENT '启用期间',
  `standard` int DEFAULT NULL COMMENT '会计制度',
  `initialized` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否已初始化',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_company_code_deleted_tenant_id` (`company_code`, `deleted`, `tenant_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 账套';

DROP TABLE IF EXISTS `fms_finance_parameter`;
CREATE TABLE `fms_finance_parameter` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `account_set_id` bigint NOT NULL COMMENT '账套编号',
  `level` int DEFAULT NULL COMMENT '科目层级',
  `subject_code_rule` varchar(64) DEFAULT NULL COMMENT '科目编码规则',
  `ledger_balance_mode` int DEFAULT NULL COMMENT '账簿余额方向模式',
  `deficit_check` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否检查现金及银行存款科目赤字',
  `voucher_review_required` bit(1) NOT NULL DEFAULT b'0' COMMENT '结账前是否要求凭证审核',
  `asset_period_locked` bit(1) NOT NULL DEFAULT b'0' COMMENT '生成折旧凭证后是否锁定以前期间资产卡片',
  `taxpayer_name` varchar(255) DEFAULT NULL COMMENT '纳税人名称',
  `taxpayer_number` varchar(64) DEFAULT NULL COMMENT '纳税人识别号',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_account_set_id_deleted_tenant_id` (`account_set_id`, `deleted`, `tenant_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 财务参数';

DROP TABLE IF EXISTS `fms_account_user`;
CREATE TABLE `fms_account_user` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `user_id` bigint DEFAULT NULL COMMENT '后台用户编号',
  `default_status` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否默认账套',
  `founder` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否账套创建人',
  `level` int NOT NULL DEFAULT 2 COMMENT '成员权限级别',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 账套用户';

DROP TABLE IF EXISTS `fms_currency`;
CREATE TABLE `fms_currency` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `code` varchar(64) DEFAULT NULL COMMENT '编码',
  `name` varchar(255) DEFAULT NULL COMMENT '币种名称',
  `exchange_rate` decimal(18,6) NOT NULL DEFAULT 0 COMMENT '汇率',
  `standard` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否本位币',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_account_set_id_code_deleted_tenant_id` (`account_set_id`, `code`, `deleted`, `tenant_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 币别';

DROP TABLE IF EXISTS `fms_subject`;
CREATE TABLE `fms_subject` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `code` varchar(64) DEFAULT NULL COMMENT '科目编码',
  `name` varchar(255) DEFAULT NULL COMMENT '科目名称',
  `parent_id` bigint NOT NULL DEFAULT 0 COMMENT '上级科目编号',
  `type` int DEFAULT NULL COMMENT '科目类型',
  `category` int DEFAULT NULL COMMENT '科目类别，在科目类型内编号，和 type 一起确定具体类别',
  `balance_direction` int DEFAULT NULL COMMENT '余额方向',
  `quantity_unit` varchar(255) DEFAULT NULL COMMENT '数量核算 计量单位',
  `cash` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否现金科目',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `level` int DEFAULT NULL COMMENT '科目层级',
  `quantity_accounting` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否启用数量核算',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `auxiliary_type_ids` longtext NULL COMMENT '辅助核算类别编号数组',
  `currency_ids` text NULL COMMENT '核算币种编号数组',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 会计科目';

DROP TABLE IF EXISTS `fms_subject_template`;
CREATE TABLE `fms_subject_template` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `code` varchar(64) DEFAULT NULL COMMENT '科目编码',
  `name` varchar(255) DEFAULT NULL COMMENT '科目名称',
  `parent_id` bigint NOT NULL DEFAULT 0 COMMENT '上级科目编号',
  `type` int DEFAULT NULL COMMENT '科目类型',
  `category` int DEFAULT NULL COMMENT '科目类别，在科目类型内编号，和 type 一起确定具体类别',
  `balance_direction` int DEFAULT NULL COMMENT '余额方向',
  `quantity_unit` varchar(255) DEFAULT NULL COMMENT '数量核算 计量单位',
  `cash` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否现金科目',
  `status` int DEFAULT NULL COMMENT '状态',
  `level` int DEFAULT NULL COMMENT '科目层级',
  `quantity_accounting` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否启用数量核算',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 科目模板';

DROP TABLE IF EXISTS `fms_auxiliary_type`;
CREATE TABLE `fms_auxiliary_type` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(255) DEFAULT NULL COMMENT '辅助核算名称',
  `system_preset` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否系统预置',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `type` int DEFAULT NULL COMMENT '类型',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_account_set_id_name_deleted_tenant_id` (`account_set_id`, `name`, `deleted`, `tenant_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 辅助核算类别';

DROP TABLE IF EXISTS `fms_auxiliary_item`;
CREATE TABLE `fms_auxiliary_item` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `code` varchar(64) DEFAULT NULL COMMENT '编码',
  `name` varchar(255) DEFAULT NULL COMMENT '名称',
  `auxiliary_type_id` bigint DEFAULT NULL COMMENT '辅助核算类别编号',
  `status` int DEFAULT NULL COMMENT '状态',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `specification` varchar(255) DEFAULT NULL COMMENT '规格（存货）',
  `unit` varchar(255) DEFAULT NULL COMMENT '单位（存货）',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_account_set_id_auxiliary_type_id_code_deleted_tenant_id` (`account_set_id`, `auxiliary_type_id`, `code`, `deleted`, `tenant_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 辅助核算项目';

DROP TABLE IF EXISTS `fms_assist_combination`;
CREATE TABLE `fms_assist_combination` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `subject_id` bigint DEFAULT NULL COMMENT '科目编号',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `items` longtext NULL COMMENT '辅助核算项目数组',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 辅助核算组合';

DROP TABLE IF EXISTS `fms_initial_balance`;
CREATE TABLE `fms_initial_balance` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `subject_id` bigint DEFAULT NULL COMMENT '科目编号',
  `auxiliary_accounting` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否启用辅助核算',
  `opening_amount` decimal(18,2) NOT NULL DEFAULT 0 COMMENT '期初金额',
  `opening_quantity` decimal(18,4) NOT NULL DEFAULT 0 COMMENT '期初数量',
  `year_debit_amount` decimal(18,2) NOT NULL DEFAULT 0 COMMENT '本年累计借方金额',
  `year_debit_quantity` decimal(18,4) NOT NULL DEFAULT 0 COMMENT '本年累计借方数量',
  `year_credit_amount` decimal(18,2) NOT NULL DEFAULT 0 COMMENT '本年累计贷方金额',
  `year_credit_quantity` decimal(18,4) NOT NULL DEFAULT 0 COMMENT '本年累计贷方数量',
  `year_opening_amount` decimal(18,2) NOT NULL DEFAULT 0 COMMENT '年初金额',
  `year_opening_quantity` decimal(18,4) NOT NULL DEFAULT 0 COMMENT '年初数量',
  `profit_loss_amount` decimal(18,2) NOT NULL DEFAULT 0 COMMENT '实际损益发生额',
  `profit_loss_quantity` decimal(18,4) NOT NULL DEFAULT 0 COMMENT '实际损益发生数量',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `assist_balances` longtext NULL COMMENT '辅助核算余额数组',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_account_set_id_subject_id_deleted_tenant_id` (`account_set_id`, `subject_id`, `deleted`, `tenant_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 科目期初余额';

DROP TABLE IF EXISTS `fms_voucher`;
CREATE TABLE `fms_voucher` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `voucher_word_id` bigint DEFAULT NULL COMMENT '凭证字编号',
  `voucher_number` int DEFAULT NULL COMMENT '凭证号',
  `voucher_time` datetime DEFAULT NULL COMMENT '凭证日期',
  `voucher_period` int GENERATED ALWAYS AS (YEAR(`voucher_time`) * 100 + MONTH(`voucher_time`)) VIRTUAL COMMENT '计算列，供查询与唯一索引使用',
  `attachment_urls` longtext NULL COMMENT '附件地址',
  `attachment_count` int NOT NULL DEFAULT 0 COMMENT '附单据张数',
  `debit_amount` decimal(18,2) NOT NULL DEFAULT 0 COMMENT '借方金额',
  `credit_amount` decimal(18,2) NOT NULL DEFAULT 0 COMMENT '贷方金额',
  `total` decimal(18,2) NOT NULL DEFAULT 0.00 COMMENT '合计金额',
  `status` int DEFAULT NULL COMMENT '状态',
  `reviewer_user_id` bigint DEFAULT NULL COMMENT '审核人后台用户编号',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 凭证';

DROP TABLE IF EXISTS `fms_voucher_entry`;
CREATE TABLE `fms_voucher_entry` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `digest` varchar(500) DEFAULT NULL COMMENT '摘要内容',
  `subject_name` varchar(255) DEFAULT NULL COMMENT '科目名称快照',
  `quantity` decimal(18,4) NOT NULL DEFAULT 0 COMMENT '数量',
  `debit_amount` decimal(18,2) NOT NULL DEFAULT 0 COMMENT '借方金额',
  `credit_amount` decimal(18,2) NOT NULL DEFAULT 0 COMMENT '贷方金额',
  `voucher_id` bigint DEFAULT NULL COMMENT '凭证编号',
  `subject_code` varchar(64) DEFAULT NULL COMMENT '科目编码快照',
  `sort` int DEFAULT NULL COMMENT '显示顺序',
  `subject_id` bigint DEFAULT NULL COMMENT '科目编号',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `unit_price` decimal(18,6) NOT NULL DEFAULT 0 COMMENT '单价',
  `assist_combination_id` bigint DEFAULT NULL COMMENT '辅助核算组合编号',
  `auxiliaries` longtext NULL COMMENT '辅助核算项目数组',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 凭证分录';

DROP TABLE IF EXISTS `fms_voucher_word`;
CREATE TABLE `fms_voucher_word` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(255) DEFAULT NULL COMMENT '凭证字',
  `print_title` varchar(255) DEFAULT NULL COMMENT '打印标题',
  `default_status` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否默认凭证字',
  `sort` int NOT NULL DEFAULT 0 COMMENT '显示顺序',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 凭证字';

DROP TABLE IF EXISTS `fms_digest`;
CREATE TABLE `fms_digest` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `content` varchar(500) DEFAULT NULL COMMENT '摘要内容',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 常用摘要';

DROP TABLE IF EXISTS `fms_finance_indicator`;
CREATE TABLE `fms_finance_indicator` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `name` varchar(100) DEFAULT NULL COMMENT '指标名称',
  `code` varchar(64) DEFAULT NULL COMMENT '指标编码',
  `type` int DEFAULT NULL COMMENT '取数报表类型',
  `formula` text NULL COMMENT '指标公式，支持报表行次公式或科目公式 JSON',
  `sort` int NOT NULL DEFAULT 0 COMMENT '展示顺序',
  `status` int NOT NULL DEFAULT 0 COMMENT '状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 首页财务指标';

DROP TABLE IF EXISTS `fms_voucher_template_category`;
CREATE TABLE `fms_voucher_template_category` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(255) DEFAULT NULL COMMENT '凭证模板分类名称',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 凭证模板分类';

DROP TABLE IF EXISTS `fms_voucher_template`;
CREATE TABLE `fms_voucher_template` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(255) DEFAULT NULL COMMENT '凭证模板名称',
  `category_id` bigint DEFAULT NULL COMMENT '凭证模板分类编号',
  `entries` longtext NULL COMMENT '凭证模板分录数组',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 凭证模板';

DROP TABLE IF EXISTS `fms_balance_sheet_config`;
CREATE TABLE `fms_balance_sheet_config` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(255) DEFAULT NULL COMMENT '配置名称',
  `row_no` int DEFAULT NULL COMMENT '行次',
  `formula` text NULL COMMENT '公式',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `editable` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否可编辑',
  `sort` int DEFAULT NULL COMMENT '显示顺序',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `level` int DEFAULT NULL COMMENT '层级',
  `row_id` int DEFAULT NULL COMMENT '行编号',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 资产负债表配置';

DROP TABLE IF EXISTS `fms_balance_sheet_report`;
CREATE TABLE `fms_balance_sheet_report` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `from_period` int DEFAULT NULL COMMENT '开始会计期间，格式为 yyyyMM',
  `to_period` int DEFAULT NULL COMMENT '结束会计期间，格式为 yyyyMM',
  `type` int DEFAULT NULL COMMENT '报表期间类型',
  `level` int DEFAULT NULL COMMENT '层级快照',
  `name` varchar(255) DEFAULT NULL COMMENT '配置名称快照',
  `row_no` int DEFAULT NULL COMMENT '行次快照',
  `formula` text NULL COMMENT '公式快照',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注快照',
  `editable` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否可编辑快照',
  `sort` int DEFAULT NULL COMMENT '显示顺序快照',
  `opening_amount` decimal(18,2) NOT NULL DEFAULT 0 COMMENT '期初金额',
  `closing_amount` decimal(18,2) NOT NULL DEFAULT 0 COMMENT '期末金额',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `settled` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否已结账',
  `row_id` int DEFAULT NULL COMMENT '行编号快照',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 资产负债表数据';

DROP TABLE IF EXISTS `fms_income_statement_config`;
CREATE TABLE `fms_income_statement_config` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(255) DEFAULT NULL COMMENT '配置名称',
  `row_no` int DEFAULT NULL COMMENT '行次',
  `formula` text NULL COMMENT '公式',
  `sort` int DEFAULT NULL COMMENT '显示顺序',
  `editable` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否可编辑',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `level` int DEFAULT NULL COMMENT '层级',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 利润表配置';

DROP TABLE IF EXISTS `fms_income_statement_report`;
CREATE TABLE `fms_income_statement_report` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `type` int DEFAULT NULL COMMENT '报表期间类型',
  `from_period` int DEFAULT NULL COMMENT '开始会计期间，格式为 yyyyMM',
  `to_period` int DEFAULT NULL COMMENT '结束会计期间，格式为 yyyyMM',
  `name` varchar(255) DEFAULT NULL COMMENT '配置名称',
  `row_no` int DEFAULT NULL COMMENT '行次',
  `formula` text NULL COMMENT '公式',
  `sort` int DEFAULT NULL COMMENT '显示顺序',
  `editable` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否可编辑',
  `current_amount` decimal(18,2) NOT NULL DEFAULT 0 COMMENT '本期金额',
  `year_amount` decimal(18,2) NOT NULL DEFAULT 0 COMMENT '本年累计金额',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `level` int DEFAULT NULL COMMENT '层级',
  `settled` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否已结账',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 利润表数据';

DROP TABLE IF EXISTS `fms_cash_flow_statement_config`;
CREATE TABLE `fms_cash_flow_statement_config` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(255) DEFAULT NULL COMMENT '配置名称',
  `row_no` int DEFAULT NULL COMMENT '行次',
  `formula` text NULL COMMENT '公式',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `editable` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否可编辑',
  `sort` int DEFAULT NULL COMMENT '显示顺序',
  `category` int DEFAULT NULL COMMENT '现金流量表分类',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `level` int DEFAULT NULL COMMENT '层级',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 现金流量表配置';

DROP TABLE IF EXISTS `fms_cash_flow_statement_report`;
CREATE TABLE `fms_cash_flow_statement_report` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `from_period` int DEFAULT NULL COMMENT '开始会计期间，格式为 yyyyMM',
  `name` varchar(255) DEFAULT NULL COMMENT '配置名称',
  `row_no` int DEFAULT NULL COMMENT '行次',
  `formula` text NULL COMMENT '公式',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `editable` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否可编辑',
  `current_amount` decimal(18,2) NOT NULL DEFAULT 0 COMMENT '本期金额',
  `year_amount` decimal(18,2) NOT NULL DEFAULT 0 COMMENT '本年累计金额',
  `sort` int DEFAULT NULL COMMENT '显示顺序',
  `category` int DEFAULT NULL COMMENT '现金流量表分类',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `to_period` int DEFAULT NULL COMMENT '结束会计期间，格式为 yyyyMM',
  `type` int DEFAULT NULL COMMENT '报表期间类型',
  `level` int DEFAULT NULL COMMENT '层级',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 现金流量表数据';

DROP TABLE IF EXISTS `fms_cash_flow_extend_config`;
CREATE TABLE `fms_cash_flow_extend_config` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(255) DEFAULT NULL COMMENT '配置名称',
  `row_no` int DEFAULT NULL COMMENT '行次',
  `formula` text NULL COMMENT '公式',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `category` int DEFAULT NULL COMMENT '现金流量表分类，目前只用 1（主表）',
  `type` int DEFAULT NULL COMMENT '公式类型',
  `current_amount` decimal(18,2) NOT NULL DEFAULT 0 COMMENT '本期金额',
  `year_amount` decimal(18,2) NOT NULL DEFAULT 0 COMMENT '本年累计金额',
  `editable` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否可编辑',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `sort` int DEFAULT NULL COMMENT '显示顺序',
  `level` int DEFAULT NULL COMMENT '层级',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 现金流量表扩展配置';

DROP TABLE IF EXISTS `fms_cash_flow_extend_data`;
CREATE TABLE `fms_cash_flow_extend_data` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(255) DEFAULT NULL COMMENT '配置名称',
  `row_no` int DEFAULT NULL COMMENT '行次',
  `formula` text NULL COMMENT '公式',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `category` int DEFAULT NULL COMMENT '现金流量表分类，目前只用 1（主表）',
  `current_amount` decimal(18,2) NOT NULL DEFAULT 0 COMMENT '本期金额',
  `year_amount` decimal(18,2) NOT NULL DEFAULT 0 COMMENT '本年累计金额',
  `from_period` int DEFAULT NULL COMMENT '开始会计期间，格式为 yyyyMM',
  `editable` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否可编辑',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `sort` int DEFAULT NULL COMMENT '显示顺序',
  `to_period` int DEFAULT NULL COMMENT '结束会计期间，格式为 yyyyMM',
  `type` int DEFAULT NULL COMMENT '报表期间类型',
  `level` int DEFAULT NULL COMMENT '层级',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 现金流量表扩展数据';

DROP TABLE IF EXISTS `fms_report_template`;
CREATE TABLE `fms_report_template` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(255) DEFAULT NULL COMMENT '配置名称',
  `row_no` int DEFAULT NULL COMMENT '行次',
  `formula` text NULL COMMENT '公式',
  `remark` varchar(500) DEFAULT NULL COMMENT '备注',
  `editable` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否可编辑',
  `sort` int DEFAULT NULL COMMENT '显示顺序',
  `row_id` int DEFAULT NULL COMMENT '行编号',
  `type` int DEFAULT NULL COMMENT '类型',
  `category` int DEFAULT NULL COMMENT '现金流量表分类',
  `level` int DEFAULT NULL COMMENT '层级',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 报表模板';

DROP TABLE IF EXISTS `fms_closing`;
CREATE TABLE `fms_closing` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(255) DEFAULT NULL COMMENT '结账名称',
  `period_end` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否期末结转',
  `subject_id` bigint DEFAULT NULL COMMENT '科目编号',
  `formula_rule` int DEFAULT NULL COMMENT '取数规则',
  `time_type` int DEFAULT NULL COMMENT '取数时间类型',
  `voucher_word_id` bigint DEFAULT NULL COMMENT '凭证字编号',
  `digest` varchar(500) DEFAULT NULL COMMENT '凭证摘要',
  `voucher_type` int DEFAULT NULL COMMENT '结转凭证类型',
  `prior_year_adjustment_subject_id` bigint DEFAULT NULL COMMENT '“以前年度损益调整”科目',
  `adjustment_closing_subject_id` bigint DEFAULT NULL COMMENT '“以前年度损益调整”科目的结转科目',
  `other_closing_subject_id` bigint DEFAULT NULL COMMENT '其他损益科目的结转科目',
  `reverse_balance` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否按余额反向结转',
  `type` int DEFAULT NULL COMMENT '类型',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `closing_day` int DEFAULT NULL COMMENT '结转损益日期，最大31，超过31默认最后一天',
  `subject_rules` longtext NULL COMMENT '结转科目规则数组',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 结账方案';

DROP TABLE IF EXISTS `fms_closing_template`;
CREATE TABLE `fms_closing_template` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `preset_code` varchar(64) DEFAULT NULL COMMENT '系统预置编码',
  `name` varchar(255) DEFAULT NULL COMMENT '模板名称',
  `category` int DEFAULT NULL COMMENT '模板分类',
  `period_end` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否期末结转',
  `subject_id` bigint DEFAULT NULL COMMENT '来源科目编号',
  `formula_rule` int DEFAULT NULL COMMENT '取数规则',
  `time_type` int DEFAULT NULL COMMENT '取数时间类型',
  `subject_rules` longtext NULL COMMENT '结转科目规则数组',
  `sort` int DEFAULT NULL COMMENT '显示顺序',
  `unique_active` int GENERATED ALWAYS AS (CASE WHEN `deleted` = b'0' THEN 1 ELSE NULL END) VIRTUAL COMMENT '计算列，供查询与唯一索引使用',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_fms_closing_template_active` (`account_set_id`, `preset_code`, `unique_active`, `tenant_id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 结账模板';

DROP TABLE IF EXISTS `fms_closing_voucher`;
CREATE TABLE `fms_closing_voucher` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `closing_id` bigint DEFAULT NULL COMMENT '结账方案编号',
  `voucher_id` bigint DEFAULT NULL COMMENT '凭证编号',
  `voucher_time` datetime DEFAULT NULL COMMENT '凭证日期',
  `amount` decimal(24,6) NOT NULL DEFAULT 0 COMMENT '结转金额',
  `closed` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否已结账',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 结账凭证';

DROP TABLE IF EXISTS `fms_closing_period`;
CREATE TABLE `fms_closing_period` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `closing_time` datetime DEFAULT NULL COMMENT '结账时间',
  `account_set_id` bigint DEFAULT NULL COMMENT '账套编号',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'FMS 结账期间';

SET FOREIGN_KEY_CHECKS = 1;
