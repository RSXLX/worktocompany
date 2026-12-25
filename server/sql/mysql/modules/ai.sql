-- yudao-module-ai-springai：47 张表
-- 由 scripts/db/generate_schema.py 从实体类与单元测试建表语句生成，请勿手工修改

SET NAMES utf8mb4;
SET FOREIGN_KEY_CHECKS = 0;

DROP TABLE IF EXISTS `ai_ppt`;
CREATE TABLE `ai_ppt` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `user_id` bigint DEFAULT NULL COMMENT '用户编号',
  `title` varchar(255) NOT NULL DEFAULT '' COMMENT '标题',
  `source` tinyint DEFAULT NULL COMMENT '素材来源',
  `content` longtext NULL COMMENT '大纲或材料文本',
  `file_url` varchar(1024) DEFAULT NULL COMMENT '上传材料文件地址',
  `prompt` varchar(1024) NOT NULL DEFAULT '' COMMENT '风格与设计要求',
  `mode` tinyint DEFAULT NULL COMMENT '格式',
  `language` varchar(16) NOT NULL DEFAULT 'zh-CN' COMMENT '语言：zh-CN、en',
  `page_count` int DEFAULT NULL COMMENT '请求页数',
  `chat_model_id` bigint DEFAULT NULL COMMENT '对话模型编号（生成分镜）',
  `image_model_id` bigint DEFAULT NULL COMMENT '绘图模型编号（整页图）',
  `slides` longtext NULL COMMENT '分镜与配图',
  `cover_url` varchar(1024) DEFAULT NULL COMMENT '封面图地址',
  `slide_count` int NOT NULL DEFAULT 0 COMMENT '分镜页数，0 表示还在分镜阶段',
  `finish_count` int NOT NULL DEFAULT 0 COMMENT '已有配图页数',
  `status` tinyint DEFAULT NULL COMMENT '状态',
  `attempt` int NOT NULL DEFAULT 0 COMMENT '生成轮次：每次进入生成中（新建、继续生成、单页重绘）加 1；切换版本也加 1',
  `error_message` varchar(1024) DEFAULT NULL COMMENT '失败原因',
  `finish_time` datetime DEFAULT NULL COMMENT '完成时间',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI PPT';

DROP TABLE IF EXISTS `ai_speech`;
CREATE TABLE `ai_speech` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `user_id` bigint DEFAULT NULL COMMENT '用户编号',
  `model_id` bigint DEFAULT NULL COMMENT '模型编号',
  `platform` varchar(32) DEFAULT NULL COMMENT '平台：提交时的快照',
  `model` varchar(64) DEFAULT NULL COMMENT '模型标识：提交时的快照',
  `provider_id` bigint DEFAULT NULL COMMENT '模型供应商编号：提交时绑定，异步任务后续按它查询',
  `input_text` longtext NULL COMMENT '朗读文本',
  `voice` varchar(64) DEFAULT NULL COMMENT '音色',
  `format` varchar(16) DEFAULT NULL COMMENT '音频格式',
  `speed` decimal(4,2) DEFAULT NULL COMMENT '语速倍数，最多两位小数；为空时为 1',
  `status` tinyint DEFAULT NULL COMMENT '状态',
  `task_id` varchar(128) DEFAULT NULL COMMENT '服务商的任务编号：异步任务（腾讯云）可轮询的编号；同步合成为空',
  `audio_url` varchar(1024) DEFAULT NULL COMMENT '音频地址',
  `audio_size` int DEFAULT NULL COMMENT '音频大小，单位：字节',
  `error_message` varchar(1024) DEFAULT NULL COMMENT '错误信息：已脱敏',
  `finish_time` datetime DEFAULT NULL COMMENT '完成时间：已完成、已失败时记录',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 语音';

DROP TABLE IF EXISTS `ai_write`;
CREATE TABLE `ai_write` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `user_id` bigint DEFAULT NULL COMMENT '用户编号',
  `type` int DEFAULT NULL COMMENT '写作类型',
  `platform` varchar(255) DEFAULT NULL COMMENT '平台',
  `model_id` bigint DEFAULT NULL COMMENT '模型编号',
  `model` varchar(255) DEFAULT NULL COMMENT '模型',
  `prompt` longtext NULL COMMENT '生成内容提示',
  `generated_content` longtext NULL COMMENT '生成的内容',
  `original_content` longtext NULL COMMENT '原文',
  `length` tinyint DEFAULT NULL COMMENT '长度提示词',
  `format` tinyint DEFAULT NULL COMMENT '格式提示词',
  `tone` tinyint DEFAULT NULL COMMENT '语气提示词',
  `language` tinyint DEFAULT NULL COMMENT '语言提示词',
  `scene_params` text NULL COMMENT '场景参数：现有列放不下的参数，只保存本场景的键；不需要参数的场景为 null',
  `error_message` varchar(255) DEFAULT NULL COMMENT '错误信息',
  `request_id` varchar(64) DEFAULT NULL COMMENT '请求编号',
  `input_tokens` bigint DEFAULT NULL COMMENT '输入 Token 数',
  `output_tokens` bigint DEFAULT NULL COMMENT '输出 Token 数',
  `total_tokens` bigint DEFAULT NULL COMMENT '合计 Token 数',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 写作';

DROP TABLE IF EXISTS `ai_request_log`;
CREATE TABLE `ai_request_log` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `request_id` varchar(64) DEFAULT NULL COMMENT '请求编号',
  `user_id` bigint DEFAULT NULL COMMENT '用户编号',
  `biz_type` tinyint DEFAULT NULL COMMENT '业务类型',
  `biz_id` bigint DEFAULT NULL COMMENT '业务编号',
  `agent_id` bigint DEFAULT NULL COMMENT 'Agent 编号',
  `session_id` bigint DEFAULT NULL COMMENT '会话编号',
  `platform` varchar(32) DEFAULT NULL COMMENT '平台',
  `model_id` bigint DEFAULT NULL COMMENT '模型编号',
  `model` varchar(64) DEFAULT NULL COMMENT '模型标志',
  `status` tinyint DEFAULT NULL COMMENT '请求状态',
  `error_message` text NULL COMMENT '错误信息',
  `begin_time` datetime DEFAULT NULL COMMENT '开始时间',
  `end_time` datetime DEFAULT NULL COMMENT '结束时间',
  `duration` bigint DEFAULT NULL COMMENT '执行时长，单位：毫秒',
  `input_tokens` bigint DEFAULT NULL COMMENT '输入 Token 数',
  `output_tokens` bigint DEFAULT NULL COMMENT '输出 Token 数',
  `total_tokens` bigint DEFAULT NULL COMMENT '合计 Token 数',
  `cache_read_input_tokens` bigint DEFAULT NULL COMMENT '缓存读取 Token 数',
  `response_metadata` longtext NULL COMMENT '响应元数据',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 请求日志';

DROP TABLE IF EXISTS `ai_skill`;
CREATE TABLE `ai_skill` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(100) DEFAULT NULL COMMENT '技能名称',
  `description` varchar(1024) NOT NULL DEFAULT '' COMMENT '技能简介',
  `version` varchar(32) NOT NULL DEFAULT '1.0.0' COMMENT '版本，仅作文本标记',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `user_id` bigint DEFAULT NULL COMMENT '所有者编号',
  `public_status` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否公开到市场',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 技能';

DROP TABLE IF EXISTS `ai_skill_file`;
CREATE TABLE `ai_skill_file` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `skill_id` bigint DEFAULT NULL COMMENT '技能编号',
  `parent_id` bigint NOT NULL DEFAULT 0 COMMENT '父目录编号',
  `name` varchar(200) DEFAULT NULL COMMENT '文件或目录名称',
  `type` tinyint NOT NULL DEFAULT 1 COMMENT '类型',
  `file_type` varchar(20) DEFAULT NULL COMMENT '文件类型，即小写的扩展名；目录为空',
  `content` longtext NULL COMMENT '文件内容；目录为空',
  `file_size` int NOT NULL DEFAULT 0 COMMENT '文件大小，单位：字节（UTF-8）；目录为 0',
  `locked` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否固定',
  `sort` int NOT NULL DEFAULT 0 COMMENT '排序',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 技能文件';

DROP TABLE IF EXISTS `ai_agent`;
CREATE TABLE `ai_agent` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `code` varchar(64) DEFAULT NULL COMMENT '内置 Agent 标识，例如说 default',
  `name` varchar(64) DEFAULT NULL COMMENT '名称',
  `description` varchar(512) DEFAULT NULL COMMENT '描述',
  `avatar` varchar(512) DEFAULT NULL COMMENT '头像',
  `category` int NOT NULL DEFAULT 0 COMMENT '分类',
  `sort` int NOT NULL DEFAULT 0 COMMENT '排序',
  `user_id` bigint DEFAULT NULL COMMENT '所属用户编号',
  `public_status` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否公开到市场',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `system_prompt` text NULL COMMENT '系统指令',
  `provider_id` bigint DEFAULT NULL COMMENT '默认供应商编号；远端 A2A 的 Agent 可为空',
  `model_id` bigint DEFAULT NULL COMMENT '默认模型编号；远端 A2A 的 Agent 可为空',
  `temperature` double DEFAULT NULL COMMENT '温度参数，为空时使用模型配置',
  `max_tokens` int DEFAULT NULL COMMENT '单条回复的最大 Token 数，为空时使用模型配置',
  `welcome_message` varchar(1024) DEFAULT NULL COMMENT '欢迎语，新会话空态展示；为空表示不显示',
  `preset_questions` text NULL COMMENT '预设问题，新会话空态的快捷问题，最多 PRESET_QUESTION_MAX_COUNT 条',
  `skill_enabled` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否启用 Skills：关闭时保留绑定，运行时不挂载 read_skill',
  `skill_ids` varchar(1024) DEFAULT NULL COMMENT 'Skills 编号集合',
  `mcp_enabled` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否启用 MCP：关闭时保留绑定，运行时不挂载',
  `mcp_ids` varchar(1024) DEFAULT NULL COMMENT 'MCP 编号集合',
  `tool_enabled` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否启用工具：关闭时保留绑定，运行时不挂载',
  `tool_ids` varchar(1024) DEFAULT NULL COMMENT '工具编号集合',
  `workflow_enabled` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否启用工作流：关闭时保留绑定，运行时不挂载',
  `workflow_ids` varchar(1024) DEFAULT NULL COMMENT '工作流编号集合：已发布的工作流挂载为可调用的工具',
  `knowledge_enabled` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否启用知识库：控制是否注册 knowledge_search 工具',
  `knowledge_base_ids` varchar(1024) DEFAULT NULL COMMENT '知识库编号集合',
  `web_search_enabled` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否启用联网搜索：开启后对话输入框显示联网按钮，按钮决定本轮是否提供 web_search、web_fetch',
  `memory_enabled` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否开启长期记忆：开启后对话时注入记忆，并由 Job 归档已完成的消息',
  `sub_agent_enabled` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否启用子 Agent：开启后对话时注册 call_agent 工具，委派任务给 subAgentIds',
  `sub_agent_ids` varchar(1024) DEFAULT NULL COMMENT '子 Agent 编号集合',
  `sandbox_config_id` bigint DEFAULT NULL COMMENT '沙箱配置编号：为空表示无沙箱（默认），技能走 read_skill；非空时执行前确保本会话的容器就绪，并挂载容器内执行的 Shell 工具',
  `sensitive_filter_enabled` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否开启敏感词过滤',
  `sensitive_word_config_id` bigint DEFAULT NULL COMMENT '敏感词配置编号：开启敏感词过滤时必填；关闭时保留已选的配置，运行时只按开关决定是否过滤',
  `hook_ids` varchar(1024) DEFAULT NULL COMMENT 'Hook 编号数组：按选择顺序执行；已停用、已删除的 Hook 运行时跳过',
  `version` varchar(32) DEFAULT '1.0.0' COMMENT '版本号，例如 1.0.0；只用于展示与人工维护，不做版本快照',
  `max_iterations` int NOT NULL DEFAULT 10 COMMENT '最大迭代轮数：一条回复里工具循环的轮数上限，一轮是模型的一次工具调用请求及其执行；',
  `show_tool_process` bit(1) NOT NULL DEFAULT b'1' COMMENT '是否在对话里展示工具调用的入参与结果',
  `tool_choice_strategy` tinyint NOT NULL DEFAULT 1 COMMENT '工具选择策略：作用于本条回复的每次模型请求',
  `tool_choice_name` varchar(100) DEFAULT NULL COMMENT '指定的工具名称（模型看到的函数名）：工具选择策略为「指定工具」时必填，只能是已选用的工具；其它策略为空',
  `task_enabled` bit(1) NOT NULL DEFAULT b'1' COMMENT '是否启用任务：提供 todo_write，把复杂任务拆成任务清单逐项推进',
  `ask_question_enabled` bit(1) NOT NULL DEFAULT b'1' COMMENT '是否启用向用户提问：提供 ask_question',
  `compaction_enabled` bit(1) NOT NULL DEFAULT b'1' COMMENT '是否启用上下文压缩',
  `compaction_config` longtext NULL COMMENT '上下文压缩参数：为空或缺省的项沿用全局配置 yudao.ai.session.compaction',
  `agent_mode` tinyint NOT NULL DEFAULT 1 COMMENT 'Agent 类型',
  `a2a_config` longtext NULL COMMENT '远端 A2A 的连接配置：Agent 类型为远端 A2A 时必填，否则为空',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_tenant_code` (`tenant_id`, `code`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI Agent DO：Agent 的归属、模型参数、能力挂载与运行配置';

DROP TABLE IF EXISTS `ai_session`;
CREATE TABLE `ai_session` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `agent_id` bigint DEFAULT NULL COMMENT 'Agent 编号',
  `user_id` bigint DEFAULT NULL COMMENT '用户编号',
  `title` varchar(64) NOT NULL DEFAULT '新会话' COMMENT '标题',
  `pinned` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否置顶',
  `pinned_time` datetime DEFAULT NULL COMMENT '置顶时间',
  `model_id` bigint DEFAULT NULL COMMENT '会话模型编号',
  `web_search` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否联网搜索：输入框的联网开关，默认关闭；发送时仍需 Agent 开启联网',
  `reasoning_level` varchar(128) DEFAULT NULL COMMENT '思考档位：为空时使用模型默认档位；切换模型时清空',
  `parent_session_id` bigint DEFAULT NULL COMMENT '父会话编号：为空表示用户创建的会话；有值表示 call_agent 创建的子会话，只读',
  `parent_message_id` bigint DEFAULT NULL COMMENT '父消息编号：发起 call_agent 的 assistant 消息',
  `parent_tool_call_id` varchar(128) DEFAULT NULL COMMENT '父工具调用编号：发起 call_agent 的 tool call id',
  `notice_status` tinyint DEFAULT NULL COMMENT '后台通知状态：为空表示同步子会话，结果是原工具结果',
  `sandbox_config_id` bigint DEFAULT NULL COMMENT '本会话绑定的沙箱配置编号：首次执行绑定沙箱的 Agent 时，取 Agent 当时的配置，与实例同一事务写入，之后不随 Agent 改配而改',
  `sandbox_instance_id` bigint DEFAULT NULL COMMENT '本会话的沙箱实例编号：首次初始化时写入，容器回收、恢复都不改；会话删除且目录清理完成后置空',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 会话';

DROP TABLE IF EXISTS `ai_session_message`;
CREATE TABLE `ai_session_message` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `session_id` bigint DEFAULT NULL COMMENT '会话编号',
  `role` varchar(16) DEFAULT NULL COMMENT '角色',
  `parts` longtext NULL COMMENT '内容分块：按到达顺序保存正文、思考与工具调用',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '生成状态',
  `model_id` bigint DEFAULT NULL COMMENT '模型编号：用户消息为发送时解析的本轮模型，助手消息为实际使用的模型',
  `model` varchar(128) DEFAULT NULL COMMENT '模型标识，冗余 getModel()',
  `web_search` bit(1) DEFAULT NULL COMMENT '本轮是否提供联网搜索，仅用户消息；为空时为没有快照的存量消息，按关闭处理',
  `reasoning_level` varchar(128) DEFAULT NULL COMMENT '本轮思考档位，仅用户消息；为空时使用模型默认档位',
  `request_id` varchar(64) DEFAULT NULL COMMENT '请求编号，与 ai_request_log 的 request_id 一一对应',
  `input_tokens` bigint DEFAULT NULL COMMENT '输入 Token 数，未知时为空',
  `output_tokens` bigint DEFAULT NULL COMMENT '输出 Token 数，未知时为空',
  `total_tokens` bigint DEFAULT NULL COMMENT '合计 Token 数：输入、输出都已知时才记录',
  `attachment_urls` text NULL COMMENT '附件地址数组，仅用户消息',
  `chunk_ids` text NULL COMMENT '引用的知识库分块编号数组，由 knowledge_search 登记',
  `web_search_pages` longtext NULL COMMENT '联网搜索的来源网页，由 web_search、web_fetch 登记',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 会话消息';

DROP TABLE IF EXISTS `ai_sandbox_config`;
CREATE TABLE `ai_sandbox_config` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(64) DEFAULT NULL COMMENT '配置名称，唯一',
  `backend_type` tinyint DEFAULT NULL COMMENT '执行后端',
  `backend_config` longtext NULL COMMENT '后端参数：Docker 的镜像与资源限制，由容器供应层在 docker run 时应用；远程 Runner 的 SSH 连接；本机 Runner 为空',
  `workspace_root` varchar(512) DEFAULT NULL COMMENT '会话工作区的根目录：执行 worker 上可访问的绝对路径（远程 Runner 也是本机的持久目录）；独立实例的目录为「根目录/租户编号/实例编号」，',
  `idle_timeout_seconds` int DEFAULT NULL COMMENT '闲置回收时间，单位：秒；以实例最后活跃时间加该秒数判断闲置',
  `reuse_enabled` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否跨会话复用容器',
  `user_ids` text NULL COMMENT '允许使用的用户编号：同时限制 Agent 编辑人能否绑定、会话的实际用户能否使用；为空表示不授权任何用户',
  `status` tinyint NOT NULL DEFAULT 1 COMMENT '状态',
  `shell_enabled` bit(1) NOT NULL DEFAULT b'1' COMMENT '是否提供命令执行工具（Bash、BashOutput、KillShell）',
  `read_enabled` bit(1) NOT NULL DEFAULT b'1' COMMENT '是否提供文件读取工具（Read）；关闭后技能改由 read_skill 从数据库读取',
  `write_enabled` bit(1) NOT NULL DEFAULT b'1' COMMENT '是否提供文件写入工具（Write、Edit）；关闭后是只读沙箱',
  `allowed_shell_commands` text NULL COMMENT '允许执行的命令名列表，例如说 python3、node、ls；为空表示不限制。',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 沙箱配置 DO：管理员维护的受管理沙箱，Agent 通过 sandbox_config_id 直接引用';

DROP TABLE IF EXISTS `ai_hook`;
CREATE TABLE `ai_hook` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(100) DEFAULT NULL COMMENT 'Hook 名称，唯一；内置 Hook 取类的简单名',
  `type` tinyint NOT NULL DEFAULT 2 COMMENT 'Hook 类型',
  `description` varchar(512) DEFAULT NULL COMMENT '说明；内置 Hook 取 getDescription()',
  `class_name` varchar(255) DEFAULT NULL COMMENT '内置 Hook 的类全名：对应一个实现 AiAgentHook 的 Spring Bean，由系统同步',
  `script_code` longtext NULL COMMENT '自定义 Hook 的 Groovy 脚本：一个实现 AiAgentHook 的类',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI Hook DO：租户内共享，只在控制台维护；Agent 通过 hook_ids 选用';

DROP TABLE IF EXISTS `ai_channel`;
CREATE TABLE `ai_channel` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(100) DEFAULT NULL COMMENT '渠道名称，同一用户下唯一',
  `type` tinyint DEFAULT NULL COMMENT '渠道类型',
  `config` longtext NULL COMMENT '凭证配置',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `user_id` bigint DEFAULT NULL COMMENT '所属用户编号',
  `remark` varchar(255) DEFAULT NULL COMMENT '备注',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 消息渠道 DO：属于创建它的用户；只用于推送（工作流「渠道消息」节点、定时任务结果），不接收入站消息';

DROP TABLE IF EXISTS `ai_automation`;
CREATE TABLE `ai_automation` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(128) DEFAULT NULL COMMENT '任务名称',
  `description` varchar(512) DEFAULT NULL COMMENT '任务描述',
  `cron_expression` varchar(64) DEFAULT NULL COMMENT 'Cron 表达式',
  `target_type` tinyint DEFAULT NULL COMMENT '目标类型',
  `target_id` bigint DEFAULT NULL COMMENT '目标编号',
  `input_payload` text NULL COMMENT '触发输入',
  `notify_channel_id` bigint DEFAULT NULL COMMENT '结果通知的消息渠道编号',
  `user_id` bigint DEFAULT NULL COMMENT '所属用户编号',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `last_execute_time` datetime DEFAULT NULL COMMENT '最近一次执行时间',
  `last_execute_status` tinyint DEFAULT NULL COMMENT '最近一次执行状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 定时任务';

DROP TABLE IF EXISTS `ai_automation_log`;
CREATE TABLE `ai_automation_log` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `automation_id` bigint DEFAULT NULL COMMENT '定时任务编号',
  `trigger_mode` tinyint NOT NULL DEFAULT 1 COMMENT '触发方式',
  `status` tinyint DEFAULT NULL COMMENT '执行状态',
  `ref_session_id` bigint DEFAULT NULL COMMENT '生成的会话编号：目标为 Agent 时',
  `ref_workflow_run_id` bigint DEFAULT NULL COMMENT '生成的运行编号：目标为工作流时',
  `output_summary` text NULL COMMENT '输出摘要',
  `error_message` text NULL COMMENT '失败原因',
  `start_time` datetime DEFAULT NULL COMMENT '开始时间',
  `end_time` datetime DEFAULT NULL COMMENT '结束时间',
  `duration_ms` bigint DEFAULT NULL COMMENT '耗时，单位：毫秒',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 定时任务执行记录';

DROP TABLE IF EXISTS `ai_sensitive_word_config`;
CREATE TABLE `ai_sensitive_word_config` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `category` int DEFAULT NULL COMMENT '分类',
  `name` varchar(100) DEFAULT NULL COMMENT '配置名称，唯一',
  `description` varchar(512) DEFAULT NULL COMMENT '描述',
  `words` longtext NULL COMMENT '敏感词：已去重；匹配时忽略大小写、全半角、繁简体',
  `action` tinyint NOT NULL DEFAULT 1 COMMENT '命中动作',
  `replacement` varchar(64) DEFAULT NULL COMMENT '替换文本：命中动作为替换时必填',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 敏感词配置 DO：管理员维护的一套词库，Agent 通过 sensitive_word_config_id 选用';

DROP TABLE IF EXISTS `ai_sandbox_instance`;
CREATE TABLE `ai_sandbox_instance` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `sandbox_config_id` bigint DEFAULT NULL COMMENT '实际使用的沙箱配置编号：创建时写入，之后不改；回收 Job 靠它找到后端',
  `workspace_path` varchar(1024) DEFAULT NULL COMMENT '挂到 /workspace 的宿主目录快照：独立实例为「工作目录根/租户编号/实例编号」，共享实例为「工作目录根/租户编号/shared/实例编号」；',
  `container_id` varchar(128) DEFAULT NULL COMMENT '当前容器编号：docker run 成功后写入，回收成功后清空；每代容器不同',
  `status` tinyint DEFAULT NULL COMMENT '状态',
  `last_active_time` datetime DEFAULT NULL COMMENT '最后活跃时间：进入初始化、开始使用、本轮执行收尾时写入；闲置从这次写入算起',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 沙箱实例 DO：一行是一个容器槽位，记录容器与最后活跃时间，不是执行历史';

DROP TABLE IF EXISTS `ai_mcp`;
CREATE TABLE `ai_mcp` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(100) DEFAULT NULL COMMENT '名称',
  `transport` varchar(32) DEFAULT NULL COMMENT '传输方式',
  `url` varchar(200) DEFAULT NULL COMMENT '服务地址，远程必填、本地为空',
  `headers` text NULL COMMENT '请求头，例如说 {"Authorization":"Bearer xxx"}',
  `config` longtext NULL COMMENT '完整 MCP 配置，JSON 对象',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `description` longtext NULL COMMENT '服务描述：展示在个人、广场、控制台与 Agent 资源选择器',
  `request_timeout_ms` bigint NOT NULL DEFAULT 60000 COMMENT '单次 MCP 请求超时，单位：毫秒',
  `user_id` bigint DEFAULT NULL COMMENT '所属用户编号',
  `public_status` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否公开到广场：管理员在控制台公开、下架',
  `allowed_tools` text NULL COMMENT '允许 Agent 使用的工具名列表；为空表示没有勾选任何工具，不向 Agent 暴露；连接配置变更时清空',
  `confirm_tools` text NULL COMMENT '调用前需要用户确认的工具名列表，必须在 allowedTools 内；为空表示都不需要确认；连接配置变更时清空',
  `tool_schemas` longtext NULL COMMENT '工具快照：最近一次测试连接发现的工具（名称、描述、入参 Schema）；连接配置变更时清空',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI MCP 服务';

DROP TABLE IF EXISTS `ai_tool`;
CREATE TABLE `ai_tool` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `code` varchar(100) DEFAULT NULL COMMENT '工具标识：对模型暴露的函数名，唯一',
  `name` varchar(100) DEFAULT NULL COMMENT '工具名称',
  `description` varchar(1024) DEFAULT NULL COMMENT '工具描述：发给模型，用于判断何时调用',
  `category` varchar(64) DEFAULT NULL COMMENT '工具分类',
  `type` tinyint DEFAULT NULL COMMENT '工具类型',
  `input_schema` text NULL COMMENT '入参 JSON Schema；为空时使用空的 object Schema（内置工具为 ToolCallback 时取其自身的 Schema）',
  `output_schema` text NULL COMMENT '出参 JSON Schema：只用于说明，不参与校验',
  `bean_name` varchar(255) DEFAULT NULL COMMENT 'Spring Bean 名称，内置工具使用',
  `script_code` longtext NULL COMMENT '脚本代码，自定义工具使用',
  `need_confirm` bit(1) NOT NULL DEFAULT b'0' COMMENT '调用前是否需要用户确认',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `user_id` bigint DEFAULT NULL COMMENT '所属用户编号',
  `public_status` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否公开到广场：管理员在控制台公开、下架',
  `version` varchar(32) DEFAULT '1.0.0' COMMENT '版本号，例如 1.0.0',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 工具';

DROP TABLE IF EXISTS `ai_memory`;
CREATE TABLE `ai_memory` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `agent_id` bigint DEFAULT NULL COMMENT 'Agent 编号',
  `user_id` bigint DEFAULT NULL COMMENT '用户编号',
  `content` longtext NULL COMMENT '记忆正文，Markdown 格式，按维度分节',
  `last_message_id` bigint NOT NULL DEFAULT 0 COMMENT '已归档的最后一条消息编号，即增量归档的水位线',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 长期记忆';

DROP TABLE IF EXISTS `ai_model_provider`;
CREATE TABLE `ai_model_provider` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(255) DEFAULT NULL COMMENT '名称',
  `api_key` varchar(1024) NOT NULL DEFAULT '' COMMENT '密钥',
  `platform` varchar(32) DEFAULT NULL COMMENT '平台',
  `url` varchar(1024) DEFAULT NULL COMMENT 'API 地址',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `headers` text NULL COMMENT '请求头，例如说 {"X-Tenant":"demo"}',
  `remark` varchar(512) DEFAULT NULL COMMENT '备注',
  `avatar` varchar(512) DEFAULT '' COMMENT '头像',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 模型供应商';

DROP TABLE IF EXISTS `ai_model`;
CREATE TABLE `ai_model` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `provider_id` bigint DEFAULT NULL COMMENT '模型供应商编号',
  `name` varchar(64) DEFAULT NULL COMMENT '模型名称',
  `description` varchar(255) DEFAULT NULL COMMENT '模型简介',
  `icon_url` varchar(1024) DEFAULT NULL COMMENT '模型图标地址',
  `model` varchar(100) DEFAULT NULL COMMENT '模型标志',
  `platform` varchar(32) DEFAULT NULL COMMENT '平台',
  `type` tinyint DEFAULT NULL COMMENT '类型',
  `sort` int DEFAULT NULL COMMENT '排序值',
  `status` tinyint DEFAULT NULL COMMENT '状态',
  `temperature` double DEFAULT NULL COMMENT '温度参数',
  `top_p` double DEFAULT NULL COMMENT '核采样参数 Top-P',
  `top_k` int DEFAULT NULL COMMENT 'Top-K 候选词采样参数',
  `context_tokens` int DEFAULT NULL COMMENT '上下文窗口 Token 数：一次请求输入、输出合计的上限',
  `max_output_tokens` int DEFAULT NULL COMMENT '输出 Token 上限：单条回复的最大 Token 数量',
  `input_modalities` varchar(1024) DEFAULT 'text' COMMENT '输入模态数组',
  `reasoning_config` longtext NULL COMMENT '思考配置',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 模型';

DROP TABLE IF EXISTS `ai_knowledge`;
CREATE TABLE `ai_knowledge` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(100) DEFAULT NULL COMMENT '知识库名称',
  `description` varchar(500) DEFAULT NULL COMMENT '知识库描述',
  `avatar` varchar(512) DEFAULT NULL COMMENT '头像',
  `user_id` bigint DEFAULT NULL COMMENT '创建用户编号',
  `public_status` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否公开到广场',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `embedding_model_id` bigint DEFAULT NULL COMMENT '向量模型编号',
  `rerank_model_id` bigint DEFAULT NULL COMMENT '重排模型编号，为空表示不重排',
  `rerank_model` varchar(100) DEFAULT NULL COMMENT '重排模型标识',
  `ocr_model_id` bigint DEFAULT NULL COMMENT '图片文字识别（OCR）模型编号，是否调用看 getImageOcrEnabled()',
  `retrieval_mode` varchar(16) NOT NULL DEFAULT 'VECTOR' COMMENT '检索模式',
  `search_index_status` tinyint NOT NULL DEFAULT 0 COMMENT '全文索引状态',
  `search_config` longtext NULL COMMENT '检索配置',
  `parse_config` longtext NULL COMMENT '解析配置；为空表示内置解析加默认选项',
  `dedup_config` longtext NULL COMMENT '上传去重配置；为空按默认值处理',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 知识库';

DROP TABLE IF EXISTS `ai_knowledge_document`;
CREATE TABLE `ai_knowledge_document` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `knowledge_id` bigint DEFAULT NULL COMMENT '知识库编号',
  `name` varchar(255) DEFAULT NULL COMMENT '文档名称',
  `url` varchar(1024) DEFAULT NULL COMMENT '文件 URL',
  `content` longtext NULL COMMENT '内容（解析后的纯文本，用于分段）',
  `content_length` int DEFAULT 0 COMMENT '文档长度',
  `tokens` int DEFAULT 0 COMMENT '文档 token 数量',
  `retrieval_count` int NOT NULL DEFAULT 0 COMMENT '召回次数',
  `process_status` tinyint NOT NULL DEFAULT 0 COMMENT '处理状态',
  `process_error_message` text NULL COMMENT '最近一次失败的可展示消息，重试开始或成功时清空',
  `process_duration` bigint DEFAULT NULL COMMENT '最近一次主流程耗时，单位毫秒',
  `process_metadata` longtext NULL COMMENT '文档处理信息：本次实际使用的解析配置、解析引擎返回的信息、自动分段实际选用的切分器',
  `chunk_count` int NOT NULL DEFAULT 0 COMMENT '当前文档未删除的分段总数（含停用分段）',
  `chunk_strategy` tinyint NOT NULL DEFAULT 1 COMMENT '分段方式',
  `chunk_max_tokens` int DEFAULT NULL COMMENT '分段最大 Token 数',
  `chunk_overlap_tokens` int DEFAULT NULL COMMENT '分段重叠 Token 数；为空按切分器默认值，处理后回写实际生效值',
  `delimiter` varchar(255) DEFAULT NULL COMMENT '分隔符：单个字面量，DELIMITER 时必填',
  `chunk_regex` varchar(255) DEFAULT NULL COMMENT '正则：REGEX 时必填',
  `chunk_model_id` bigint DEFAULT NULL COMMENT '智能分段使用的对话模型编号：SMART 时必填',
  `file_type` varchar(32) DEFAULT NULL COMMENT '文件格式，例如 pdf、docx',
  `file_size` bigint DEFAULT NULL COMMENT '原文件字节数',
  `source` tinyint NOT NULL DEFAULT 10 COMMENT '导入方式',
  `content_hash` varchar(64) DEFAULT NULL COMMENT '解析文本的 SHA-256',
  `page_count` int DEFAULT NULL COMMENT '总页数',
  `element_count` int DEFAULT NULL COMMENT '结构元素数量',
  `table_count` int DEFAULT NULL COMMENT '表格数量',
  `image_count` int NOT NULL DEFAULT 0 COMMENT '入库图片数',
  `md_content` longtext NULL COMMENT '结构化解析产出的 Markdown',
  `replace_document_id` bigint DEFAULT NULL COMMENT '覆盖导入：待替换的旧文档编号',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 知识库-文档';

DROP TABLE IF EXISTS `ai_knowledge_chunk`;
CREATE TABLE `ai_knowledge_chunk` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `knowledge_id` bigint DEFAULT NULL COMMENT '知识库编号',
  `document_id` bigint DEFAULT NULL COMMENT '文档编号',
  `content` longtext NULL COMMENT '分段内容',
  `content_length` int DEFAULT NULL COMMENT '分段内容长度',
  `vector_id` varchar(100) DEFAULT NULL COMMENT '向量库的编号',
  `tokens` int DEFAULT NULL COMMENT 'token 数量',
  `retrieval_count` int NOT NULL DEFAULT 0 COMMENT '召回次数',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `sort` int NOT NULL DEFAULT 0 COMMENT '文档内排序，从 1 开始；图片派生分段追加在正文之后',
  `paragraph_index` int DEFAULT NULL COMMENT '原文段落序号，从 0 开始；解析器不能可靠提供位置时为空',
  `content_hash` varchar(64) DEFAULT NULL COMMENT '参与索引文本的 SHA-256',
  `source` tinyint NOT NULL DEFAULT 10 COMMENT '来源',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 知识库-文档分段';

DROP TABLE IF EXISTS `ai_knowledge_document_image`;
CREATE TABLE `ai_knowledge_document_image` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `knowledge_id` bigint DEFAULT NULL COMMENT '知识库编号',
  `document_id` bigint DEFAULT NULL COMMENT '文档编号',
  `sort` int NOT NULL DEFAULT 0 COMMENT '文档内展示顺序，从 1 开始',
  `page_no` int DEFAULT NULL COMMENT '来源页码，从 1 开始；PPTX 为幻灯片序号，无可靠分页的 DOCX 为空',
  `caption` text NULL COMMENT '完整图注，例如「图 5 合格证列表」',
  `figure_no` varchar(64) DEFAULT NULL COMMENT '图号，例如「图 5」「Figure 2-1」',
  `figure_title` varchar(512) DEFAULT NULL COMMENT '图题，例如「合格证列表」',
  `section_title` varchar(512) DEFAULT NULL COMMENT '所属章节标题',
  `chunk_id` bigint DEFAULT NULL COMMENT '关联的图片派生检索分段编号',
  `ocr_text` text NULL COMMENT 'OCR 识别文本',
  `url` varchar(1024) DEFAULT NULL COMMENT '图片地址：文件服务返回的稳定地址；私有存储读取时按文档权限生成临时访问地址',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 知识库-文档图片 DO：一图一行，文件本体走文件服务，这里只记稳定 URL';

DROP TABLE IF EXISTS `ai_workflow`;
CREATE TABLE `ai_workflow` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `name` varchar(64) DEFAULT NULL COMMENT '工作流名称',
  `code` varchar(64) DEFAULT NULL COMMENT '工作流标识',
  `graph` text NULL COMMENT '工作流模型 JSON 数据：草稿，保存、调试使用；正式运行使用 version 对应的 getGraph()',
  `version` int DEFAULT NULL COMMENT '线上版本号，从 1 开始，每次发布加 1；为空表示还没有发布',
  `user_id` bigint DEFAULT NULL COMMENT '所属用户编号',
  `public_status` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否公开到工作流广场：公开后同租户用户可以运行、复制线上版本',
  `remark` varchar(256) DEFAULT NULL COMMENT '备注',
  `status` tinyint NOT NULL DEFAULT 0 COMMENT '状态',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 工作流';

DROP TABLE IF EXISTS `ai_workflow_version`;
CREATE TABLE `ai_workflow_version` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `workflow_id` bigint DEFAULT NULL COMMENT '工作流编号',
  `version` int DEFAULT NULL COMMENT '版本号，从 1 开始，同一个工作流内递增',
  `graph` text NULL COMMENT '图 JSON：发布时的草稿快照，已通过完整校验',
  `remark` varchar(512) DEFAULT NULL COMMENT '发布说明',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 工作流版本';

DROP TABLE IF EXISTS `ai_workflow_run`;
CREATE TABLE `ai_workflow_run` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `workflow_id` bigint DEFAULT NULL COMMENT '工作流编号',
  `version` int DEFAULT NULL COMMENT '版本号：正式运行使用的工作流版本；为空表示草稿调试',
  `graph` text NULL COMMENT '图 JSON：只在草稿调试时保存请求中的画布；正式运行为空，运行图按 version 读取 getGraph()',
  `status` tinyint DEFAULT NULL COMMENT '状态',
  `user_id` bigint DEFAULT NULL COMMENT '触发用户编号，即触发本次运行的系统用户；显式保存，用于用量归属并保留历史',
  `inputs` longtext NULL COMMENT '调用参数',
  `outputs` longtext NULL COMMENT '结束节点输出，仅成功时有值',
  `error_message` text NULL COMMENT '失败原因',
  `start_time` datetime DEFAULT NULL COMMENT '开始时间',
  `end_time` datetime DEFAULT NULL COMMENT '结束时间',
  `duration` bigint DEFAULT NULL COMMENT '耗时，单位：毫秒',
  `checkpoint` text NULL COMMENT '检查点 JSON：执行在人工确认节点前挂起时，在改为等待确认、插入等待确认的节点运行的同一事务中写入最新一个检查点',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 工作流运行';

DROP TABLE IF EXISTS `ai_workflow_node_run`;
CREATE TABLE `ai_workflow_node_run` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `run_id` bigint DEFAULT NULL COMMENT '运行编号',
  `node_key` varchar(128) DEFAULT NULL COMMENT '节点编号',
  `iteration_index` int DEFAULT NULL COMMENT '循环轮次，从 0 开始；循环外为 ITERATION_INDEX_NONE',
  `status` tinyint DEFAULT NULL COMMENT '状态',
  `inputs` longtext NULL COMMENT '解析引用后的输入，完整保存',
  `outputs` longtext NULL COMMENT '输出，完整保存',
  `error_message` text NULL COMMENT '失败 / 取消原因',
  `retry_count` int DEFAULT NULL COMMENT '已重试次数',
  `start_time` datetime DEFAULT NULL COMMENT '开始时间',
  `end_time` datetime DEFAULT NULL COMMENT '结束时间',
  `duration` bigint DEFAULT NULL COMMENT '耗时，单位：毫秒',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 工作流节点运行';

DROP TABLE IF EXISTS `ai_image`;
CREATE TABLE `ai_image` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `user_id` bigint DEFAULT NULL COMMENT '用户编号',
  `prompt` text NULL COMMENT '提示词',
  `negative_prompt` text NULL COMMENT '不希望出现的内容（反向提示词）',
  `input_images` longtext NULL COMMENT '输入图片：参考图、融图、换脸、cref、sref、蒙版',
  `platform` varchar(64) DEFAULT NULL COMMENT '平台',
  `mode` int DEFAULT NULL COMMENT '生成方式',
  `model_id` bigint DEFAULT NULL COMMENT '模型编号',
  `model` varchar(64) DEFAULT NULL COMMENT '模型标识',
  `provider_id` bigint DEFAULT NULL COMMENT '提交时使用的模型供应商编号，后续的按钮动作、同步沿用',
  `width` int DEFAULT NULL COMMENT '图片宽度',
  `height` int DEFAULT NULL COMMENT '图片高度',
  `status` tinyint DEFAULT NULL COMMENT '生成状态',
  `progress` int DEFAULT NULL COMMENT '进度，0-100',
  `finish_time` datetime DEFAULT NULL COMMENT '完成时间',
  `error_message` text NULL COMMENT '绘画错误信息',
  `pic_url` text NULL COMMENT '图片地址',
  `public_status` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否公开',
  `options` longtext NULL COMMENT '通用模型的绘制参数',
  `midjourney_options` longtext NULL COMMENT 'Midjourney 的绘制参数',
  `seedream_options` longtext NULL COMMENT 'Seedream 的绘制参数',
  `task_id` varchar(128) DEFAULT NULL COMMENT '上游服务商的任务编号',
  `parent_id` bigint DEFAULT NULL COMMENT '来源记录编号：Midjourney 按钮动作、局部重绘的来源',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 绘画';

DROP TABLE IF EXISTS `ai_music`;
CREATE TABLE `ai_music` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `user_id` bigint DEFAULT NULL COMMENT '用户编号',
  `generate_mode` int DEFAULT NULL COMMENT '生成模式',
  `platform` varchar(64) DEFAULT NULL COMMENT '平台',
  `model_id` bigint DEFAULT NULL COMMENT '模型编号',
  `model` varchar(64) DEFAULT NULL COMMENT '模型标识（mv），冗余 getModel()',
  `provider_id` bigint DEFAULT NULL COMMENT '模型供应商编号（提交时绑定）',
  `title` varchar(256) DEFAULT NULL COMMENT '音乐名称',
  `prompt` text NULL COMMENT '歌曲描述（灵感模式）',
  `lyric` text NULL COMMENT '歌词',
  `tags` varchar(1024) DEFAULT NULL COMMENT '音乐风格，多个使用英文逗号分隔',
  `make_instrumental` bit(1) DEFAULT NULL COMMENT '是否纯音乐',
  `ref_music_id` bigint DEFAULT NULL COMMENT '来源音乐编号（续写、拼接）',
  `extend_seconds` int DEFAULT NULL COMMENT '续写起点（秒）',
  `cover_url` text NULL COMMENT '封面地址',
  `audio_url` text NULL COMMENT '音频地址',
  `video_url` text NULL COMMENT '视频地址：只记录中转返回值，不转存，可能为空',
  `duration` double DEFAULT NULL COMMENT '时长（秒）',
  `status` tinyint DEFAULT NULL COMMENT '状态',
  `progress` int DEFAULT NULL COMMENT '进度（0-100）',
  `error_message` varchar(1024) DEFAULT NULL COMMENT '错误信息',
  `public_status` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否公开',
  `play_count` int NOT NULL DEFAULT 0 COMMENT '播放次数',
  `task_id` varchar(128) DEFAULT NULL COMMENT '供应商任务编号',
  `clip_id` varchar(128) DEFAULT NULL COMMENT '供应商歌曲编号；占位行拆分前为空',
  `finish_time` datetime DEFAULT NULL COMMENT '完成时间',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 音乐';

DROP TABLE IF EXISTS `ai_drama_project`;
CREATE TABLE `ai_drama_project` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `user_id` bigint DEFAULT NULL COMMENT '用户编号',
  `name` varchar(128) DEFAULT NULL COMMENT '项目名称',
  `description` varchar(1024) DEFAULT NULL COMMENT '项目简介：AI 润色故事想法的结果，也作为生成剧本的输入',
  `idea` text NULL COMMENT '故事想法',
  `style` int DEFAULT NULL COMMENT '画风',
  `aesthetic_skill_id` bigint DEFAULT NULL COMMENT '审美技能编号：出图时使用的视觉风格技能；为空表示不使用',
  `director_skill_id` bigint DEFAULT NULL COMMENT '导演技能编号：导演风格技能；为空表示不使用',
  `storyboard_skill_ids` text NULL COMMENT '分镜技能编号数组：规划、审阅分镜时按顺序使用',
  `status` int DEFAULT NULL COMMENT '项目状态',
  `public_status` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否公开：只有成片成功后才能公开',
  `compose_aspect_ratio` varchar(16) DEFAULT NULL COMMENT '画幅，默认 9:16：项目的设置，用于生成镜头视频与成片',
  `compose_transition_type` int DEFAULT NULL COMMENT '转场类型',
  `compose_transition_duration_seconds` double DEFAULT NULL COMMENT '转场时长（秒）',
  `compose_status` int DEFAULT NULL COMMENT '最近一次成片的状态',
  `compose_task_id` varchar(64) DEFAULT NULL COMMENT '合成任务编号：每次提交合成生成一个；异步合成的最终回写以它为条件，被标记失败后又重新合成时，旧的执行结果不再写入',
  `compose_progress` int DEFAULT NULL COMMENT '合成进度，0 ~ 100',
  `compose_file_url` text NULL COMMENT '成片地址（文件服务）',
  `compose_duration` double DEFAULT NULL COMMENT '成片时长（秒）',
  `compose_storyboard_count` int DEFAULT NULL COMMENT '成片镜头数：成片实际拼接的镜头数，合成时可只选部分镜头',
  `compose_error_message` varchar(1024) DEFAULT NULL COMMENT '合成失败原因',
  `compose_finish_time` datetime DEFAULT NULL COMMENT '最近一次合成完成时间',
  `compose_videos` longtext NULL COMMENT '成片使用的镜头视频：按拼接顺序，合成成功时记录提交合成时的镜头与视频地址；',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 短剧项目';

DROP TABLE IF EXISTS `ai_video`;
CREATE TABLE `ai_video` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `user_id` bigint DEFAULT NULL COMMENT '用户编号',
  `type` int DEFAULT NULL COMMENT '创作类型',
  `mode` varchar(32) DEFAULT NULL COMMENT '生成方式：只有视频生成使用',
  `platform` varchar(64) DEFAULT NULL COMMENT '平台',
  `model_id` bigint DEFAULT NULL COMMENT '模型编号',
  `model` varchar(64) DEFAULT NULL COMMENT '模型标识，冗余 getModel()；即梦为 req_key',
  `provider_id` bigint DEFAULT NULL COMMENT '模型供应商编号（提交时绑定）',
  `prompt` text NULL COMMENT '提示词：数字人口播、动作模仿可为空',
  `resolution` varchar(32) DEFAULT NULL COMMENT '分辨率，例如 720p、1080P（大小写按模型）',
  `ratio` varchar(32) DEFAULT NULL COMMENT '画面比例，例如 16:9、9:16',
  `duration` int DEFAULT NULL COMMENT '时长（秒）：未指定时，完成后取服务商返回的时长',
  `options` longtext NULL COMMENT '其它生成参数快照：「做同款」带回表单',
  `input_urls` longtext NULL COMMENT '输入文件：键为角色，值为文件服务的地址',
  `status` tinyint DEFAULT NULL COMMENT '状态',
  `progress` int DEFAULT NULL COMMENT '进度（0-100）：服务商不返回进度，目前只在完成时置为 100',
  `task_id` varchar(128) DEFAULT NULL COMMENT '服务商的任务编号',
  `error_message` text NULL COMMENT '错误信息',
  `finish_time` datetime DEFAULT NULL COMMENT '完成时间',
  `video_url` text NULL COMMENT '视频地址：转存到文件服务后的地址，不保存服务商的临时地址',
  `cover_url` text NULL COMMENT '封面地址',
  `public_status` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否公开',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 视频';

DROP TABLE IF EXISTS `ai_drama_storyboard`;
CREATE TABLE `ai_drama_storyboard` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `project_id` bigint DEFAULT NULL COMMENT '项目编号',
  `script_id` bigint DEFAULT NULL COMMENT '采用的剧本编号',
  `scene_no` int DEFAULT NULL COMMENT '镜头序号',
  `title` varchar(256) DEFAULT NULL COMMENT '镜头标题',
  `source_text` text NULL COMMENT '剧本原文：本镜对应的剧本片段',
  `scene_text` text NULL COMMENT '画面描述：本镜画面内容的文字说明，用于展示',
  `scene_type` int DEFAULT NULL COMMENT '场景类型',
  `shot_type` varchar(64) DEFAULT NULL COMMENT '景别',
  `camera_move` varchar(64) DEFAULT NULL COMMENT '运镜',
  `duration` int DEFAULT NULL COMMENT '预计时长（秒）',
  `photography_rules` longtext NULL COMMENT '摄影规则：光线、景深、构图、色调等，JSON 对象',
  `acting_notes` longtext NULL COMMENT '表演指导：逐个出镜角色的表演指令',
  `image_prompt` text NULL COMMENT '图片提示词：生成起始帧图片使用',
  `video_prompt` text NULL COMMENT '视频提示词',
  `dialogues` longtext NULL COMMENT '台词正文：按顺序的发言人与台词',
  `characters` longtext NULL COMMENT '出场角色：每个角色引用一个形象，并指定站位',
  `location_id` bigint DEFAULT NULL COMMENT '引用的场景编号',
  `visual_asset_ids` text NULL COMMENT '本镜显式指定的道具编号：优先于道具的默认关联 getShotNumbers()',
  `continuity` longtext NULL COMMENT '连续性设置：逐镜可选的生成设置',
  `task_id` varchar(128) DEFAULT NULL COMMENT '上游视频任务编号',
  `video_status` int DEFAULT NULL COMMENT '镜头视频状态',
  `video_url` text NULL COMMENT '镜头视频地址（文件服务）',
  `last_frame_url` text NULL COMMENT '镜头视频尾帧地址（文件服务）：供下一镜承接',
  `video_model_id` bigint DEFAULT NULL COMMENT '镜头的视频模型编号：编辑时可预设，生成时优先使用；也记录生成使用的，查询任务时按它取密钥',
  `video_model` varchar(64) DEFAULT NULL COMMENT '视频模型标识：生成时的快照',
  `video_resolution` varchar(32) DEFAULT NULL COMMENT '生成使用的分辨率，例如 720p、768P（大小写按模型）：重新提交时沿用；空串表示不传',
  `error_message` varchar(1024) DEFAULT NULL COMMENT '镜头视频失败原因',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 短剧分镜（镜头）';

DROP TABLE IF EXISTS `ai_drama_video_submission`;
CREATE TABLE `ai_drama_video_submission` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `request_id` varchar(64) DEFAULT NULL COMMENT '请求编号：前端每次提交生成的 UUID，同一请求重复提交时据此识别',
  `project_id` bigint DEFAULT NULL COMMENT '项目编号',
  `storyboard_id` bigint DEFAULT NULL COMMENT '分镜编号',
  `parameters_hash` varchar(64) DEFAULT NULL COMMENT '参数哈希：提交参数的 SHA-256，同一请求编号的参数不一致时拒绝；只存哈希，不存完整参数',
  `model_id` bigint DEFAULT NULL COMMENT '视频模型编号',
  `model` varchar(64) DEFAULT NULL COMMENT '视频模型标识：提交时的快照',
  `first_frame_url` text NULL COMMENT '本次提交的首帧地址：图生视频时为提交的首帧，参考生视频、文生视频时为空',
  `task_id` varchar(128) DEFAULT NULL COMMENT '上游视频任务编号：服务商受理后返回',
  `status` int DEFAULT NULL COMMENT '状态',
  `video_url` text NULL COMMENT '视频地址（文件服务）',
  `last_frame_url` text NULL COMMENT '视频尾帧地址（文件服务）',
  `error_message` varchar(1024) DEFAULT NULL COMMENT '失败原因',
  `previous_video` longtext NULL COMMENT '提交前的视频：提交时分镜的视频快照',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 短剧镜头视频提交记录 DO：每次提交镜头视频一条，记录提交参数、上游任务与结果，以及提交前的视频';

DROP TABLE IF EXISTS `ai_drama_canvas`;
CREATE TABLE `ai_drama_canvas` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `project_id` bigint DEFAULT NULL COMMENT '项目编号',
  `revision` bigint DEFAULT NULL COMMENT '修订号：每次保存加 1，用于避免多个窗口互相覆盖',
  `document` longtext NULL COMMENT '画布文档：节点、连线等，JSON 对象',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 短剧画布 DO：短剧项目内的流程画布，每个项目一份';

DROP TABLE IF EXISTS `ai_drama_director`;
CREATE TABLE `ai_drama_director` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `project_id` bigint DEFAULT NULL COMMENT '项目编号',
  `node_id` varchar(180) DEFAULT NULL COMMENT '画布节点编号：对应画布中预演节点的 id',
  `revision` bigint DEFAULT NULL COMMENT '修订号：每次保存加 1，用于避免多个窗口互相覆盖',
  `document` longtext NULL COMMENT '导演台文档：场景、机位、角色走位等，JSON 对象',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 短剧导演台 DO：短剧项目画布中预演节点对应的导演台文档，每个节点一份';

DROP TABLE IF EXISTS `ai_asr`;
CREATE TABLE `ai_asr` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `user_id` bigint DEFAULT NULL COMMENT '用户编号',
  `model_id` bigint DEFAULT NULL COMMENT '模型编号',
  `model_name` varchar(64) NOT NULL DEFAULT '' COMMENT '模型名字，冗余 getName()',
  `platform` varchar(32) DEFAULT NULL COMMENT '平台，冗余 getPlatform()',
  `model` varchar(255) NOT NULL DEFAULT '' COMMENT '模型标识，冗余 getModel()',
  `file_name` varchar(255) NOT NULL DEFAULT '' COMMENT '音频文件名',
  `audio_url` varchar(1024) DEFAULT NULL COMMENT '音频文件地址',
  `status` tinyint DEFAULT NULL COMMENT '识别状态',
  `original_text` longtext NULL COMMENT '识别出的原文；音频中没有语音时为空字符串',
  `edited_text` longtext NULL,
  `error_message` varchar(1024) DEFAULT NULL COMMENT '失败原因',
  `duration` int DEFAULT NULL COMMENT '识别耗时，单位：毫秒',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 语音识别';

DROP TABLE IF EXISTS `ai_drama_audio`;
CREATE TABLE `ai_drama_audio` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `project_id` bigint DEFAULT NULL COMMENT '项目编号',
  `character_id` bigint DEFAULT NULL COMMENT '角色编号：角色样音时为样音所属的角色；旁白、对白为空（对白的发言角色按分镜的台词确定）',
  `type` tinyint DEFAULT NULL COMMENT '类型',
  `name` varchar(128) DEFAULT NULL COMMENT '名称',
  `text` text NULL COMMENT '文案：合成本条音频的文本',
  `voice` varchar(128) DEFAULT NULL COMMENT '音色：合成本条音频使用的 TTS 音色',
  `storyboard_id` bigint DEFAULT NULL COMMENT '分镜编号：对白时为所属的分镜；其它类型为空（配乐、参考音频见 storyboardIds）',
  `duration` decimal(10,3) DEFAULT NULL COMMENT '时长（秒）：保留小数，配乐、参考音频、角色样音按实际时长裁剪与混音',
  `file_url` varchar(1024) DEFAULT NULL COMMENT '文件地址（文件服务）',
  `storyboard_ids` longtext NULL COMMENT '使用的分镜编号数组：配乐、参考音频使用；为空表示未选用（候选）',
  `volume` decimal(4,2) DEFAULT NULL COMMENT '音量：0 ~ 1，配乐混音使用',
  `start_offset` decimal(10,3) DEFAULT NULL COMMENT '起播位置（秒）：从音频的第几秒开始使用',
  `music_id` bigint DEFAULT NULL COMMENT 'AI 音乐编号：本项目生成的配乐使用，生成中为占位的那首，选用后为选中的那首；同批生成的其它版本由 AI 音乐记录提供；上传的音频为空',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 短剧音频 DO：角色样音、旁白、对白、配乐、参考音频';

DROP TABLE IF EXISTS `ai_drama_character_appearance`;
CREATE TABLE `ai_drama_character_appearance` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `character_id` bigint DEFAULT NULL COMMENT '角色编号',
  `appearance_index` int DEFAULT NULL COMMENT '形象序号，从 0 开始：0 表示主形象，其余为角色下的第几个变化形象',
  `change_reason` varchar(255) DEFAULT NULL COMMENT '形象变化原因，例如换装、受伤',
  `description` longtext NULL COMMENT '形象设定',
  `reference_image_url` varchar(1024) DEFAULT NULL COMMENT '形象参考图：区别于角色的参考图 getReferenceImageUrl()',
  `image_urls` longtext NULL COMMENT '候选图地址数组（文件服务）',
  `image_descriptions` longtext NULL COMMENT '候选图描述数组：与 imageUrls 按下标一一对应，为生成该图时的提示词',
  `selected_index` int DEFAULT NULL COMMENT '选用的候选下标',
  `previous_image_urls` longtext NULL COMMENT '上一轮候选图地址数组：重新生成后保留，用于撤销',
  `previous_descriptions` longtext NULL COMMENT '上一轮候选图描述数组：与 previousImageUrls 按下标一一对应',
  `model_id` bigint DEFAULT NULL COMMENT '最近一次出图使用的绘画模型编号：供重试与展示',
  `task_id` varchar(64) DEFAULT NULL COMMENT '出图任务编号：每次提交出图生成一个；异步出图的最终回写以它为条件，被标记失败后又重新提交时，旧的执行结果不再写入',
  `status` tinyint DEFAULT NULL COMMENT '最近一次生成的状态',
  `error_message` varchar(1024) DEFAULT NULL COMMENT '生成失败原因',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 短剧角色形象版本';

DROP TABLE IF EXISTS `ai_drama_character`;
CREATE TABLE `ai_drama_character` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `project_id` bigint DEFAULT NULL COMMENT '项目编号',
  `name` varchar(128) DEFAULT NULL COMMENT '角色名称',
  `aliases` varchar(255) DEFAULT NULL COMMENT '别名、称呼，多个以逗号分隔：用于识别剧本、分镜中的角色',
  `role_level` varchar(8) DEFAULT NULL COMMENT '角色层级',
  `sex` tinyint DEFAULT NULL COMMENT '性别',
  `age_range` varchar(64) DEFAULT NULL COMMENT '年龄段，例如「约二十五岁」「成年」',
  `personality_tags` longtext NULL COMMENT '性格标签数组',
  `costume_tier` tinyint DEFAULT NULL COMMENT '服装华丽度',
  `description` longtext NULL COMMENT '角色设定',
  `prompt` text NULL COMMENT '角色出图提示词',
  `reference_image_url` varchar(1024) DEFAULT NULL COMMENT '角色参考图',
  `voice_description` varchar(512) DEFAULT NULL COMMENT '声音描述：自然语言描述角色的声音，例如「三十岁男声，低沉、语速偏慢」，生成角色样音时使用',
  `sample_text` varchar(1024) DEFAULT NULL COMMENT '样音文本：生成角色样音时朗读的正文',
  `sample_audio_id` bigint DEFAULT NULL COMMENT '当前选用的角色样音编号：为空表示未选',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 短剧角色';

DROP TABLE IF EXISTS `ai_drama_location`;
CREATE TABLE `ai_drama_location` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `project_id` bigint DEFAULT NULL COMMENT '项目编号',
  `name` varchar(128) DEFAULT NULL COMMENT '场景名称',
  `description` longtext NULL COMMENT '场景设定',
  `crowd` bit(1) DEFAULT NULL COMMENT '是否有背景人群',
  `crowd_description` varchar(512) DEFAULT NULL COMMENT '背景人群描述',
  `available_slots` longtext NULL COMMENT '可站位置数组：分镜中角色的站位从中选取',
  `descriptions` longtext NULL COMMENT '出图描述数组：多条差异化的场景出图描述',
  `image_urls` longtext NULL COMMENT '候选图地址数组（文件服务）',
  `image_descriptions` longtext NULL COMMENT '候选图描述数组：与 imageUrls 按下标一一对应，为生成该图时的提示词',
  `selected_index` int DEFAULT NULL COMMENT '选用的候选下标',
  `previous_image_urls` longtext NULL COMMENT '上一轮候选图地址数组：重新生成后保留，用于撤销',
  `previous_descriptions` longtext NULL COMMENT '上一轮候选图描述数组：与 previousImageUrls 按下标一一对应',
  `model_id` bigint DEFAULT NULL COMMENT '最近一次出图使用的绘画模型编号：供重试与展示',
  `reference_image_url` varchar(1024) DEFAULT NULL COMMENT '用户参考图',
  `task_id` varchar(64) DEFAULT NULL COMMENT '出图任务编号：每次提交出图生成一个；异步出图的最终回写以它为条件，被标记失败后又重新提交时，旧的执行结果不再写入',
  `status` tinyint DEFAULT NULL COMMENT '最近一次生成的状态',
  `error_message` varchar(1024) DEFAULT NULL COMMENT '生成失败原因',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 短剧场景';

DROP TABLE IF EXISTS `ai_drama_motion_reference`;
CREATE TABLE `ai_drama_motion_reference` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `project_id` bigint DEFAULT NULL COMMENT '项目编号',
  `name` varchar(128) DEFAULT NULL COMMENT '名称',
  `file_url` varchar(1024) DEFAULT NULL COMMENT '视频地址（文件服务）：分镜选用时写入 getReferenceVideoUrls()',
  `duration` decimal(10,3) DEFAULT NULL COMMENT '时长（秒）',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 短剧动作参考 DO：短剧项目内上传的动作参考视频素材';

DROP TABLE IF EXISTS `ai_drama_script`;
CREATE TABLE `ai_drama_script` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `project_id` bigint DEFAULT NULL COMMENT '项目编号',
  `title` varchar(255) DEFAULT NULL COMMENT '剧本标题',
  `tone` varchar(255) DEFAULT NULL COMMENT '叙事基调',
  `outline` text NULL COMMENT '剧情大纲：公开作品作为剧情简介',
  `content` longtext NULL COMMENT '剧本正文',
  `source` tinyint DEFAULT NULL COMMENT '剧本来源',
  `creation_mode` tinyint DEFAULT NULL COMMENT '创作模式：生成、打磨剧本时的创作方式',
  `source_material` longtext NULL COMMENT '创作资料：生成、打磨剧本时参考的原始资料',
  `worldbuilding` text NULL COMMENT '世界观设定：生成、打磨剧本时使用',
  `revision_note` text NULL COMMENT '修订要求：本版剧本当前的制作与修订要求，修改时整体替换；之前的要求保留在旧版本剧本中',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 短剧剧本';

DROP TABLE IF EXISTS `ai_drama_visual_asset`;
CREATE TABLE `ai_drama_visual_asset` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `project_id` bigint DEFAULT NULL COMMENT '项目编号',
  `storyboard_id` bigint DEFAULT NULL COMMENT '所属分镜编号：关键帧所属的分镜；道具等未绑定分镜时为空',
  `parent_id` bigint DEFAULT NULL COMMENT '父资产编号：历史记录所属的当前资产；当前资产为空',
  `kind` tinyint DEFAULT NULL COMMENT '资产类型',
  `title` varchar(255) DEFAULT NULL COMMENT '资产名称',
  `prompt` text NULL COMMENT '出图提示词',
  `reference_images` longtext NULL COMMENT '出图参考：参考图及判断关键帧是否过期的版本',
  `image_url` varchar(1024) DEFAULT NULL COMMENT '结果图地址（文件服务）',
  `model_id` bigint DEFAULT NULL COMMENT '生成使用的绘画模型编号',
  `model` varchar(64) DEFAULT NULL COMMENT '模型标识：生成时的快照',
  `source_hash` varchar(64) DEFAULT NULL COMMENT '出图输入摘要：对本次出图的输入计算，用于判断当前生成输入是否已变更',
  `task_id` varchar(128) DEFAULT NULL COMMENT '出图任务编号：每次提交出图生成一个；异步出图的最终回写以它为条件，被标记失败后又重新提交时，旧的执行结果不再写入',
  `status` tinyint DEFAULT NULL COMMENT '最近一次生成的状态',
  `error_message` varchar(1024) DEFAULT NULL COMMENT '失败原因',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 短剧视觉资产（道具等）';

DROP TABLE IF EXISTS `ai_mind_map`;
CREATE TABLE `ai_mind_map` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `user_id` bigint DEFAULT NULL COMMENT '用户编号',
  `prompt` text NULL COMMENT '生成内容提示',
  `generated_content` longtext NULL COMMENT '生成的内容',
  `platform` varchar(64) DEFAULT NULL COMMENT '平台',
  `model_id` bigint DEFAULT NULL COMMENT '模型编号',
  `model` varchar(50) DEFAULT NULL COMMENT '模型',
  `error_message` varchar(1024) DEFAULT NULL COMMENT '错误信息',
  `request_id` varchar(64) DEFAULT NULL COMMENT '请求编号',
  `input_tokens` bigint DEFAULT NULL COMMENT '输入 Token 数',
  `output_tokens` bigint DEFAULT NULL COMMENT '输出 Token 数',
  `total_tokens` bigint DEFAULT NULL COMMENT '合计 Token 数',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 思维导图';

DROP TABLE IF EXISTS `ai_ocr`;
CREATE TABLE `ai_ocr` (
  `id` bigint NOT NULL AUTO_INCREMENT COMMENT '编号',
  `user_id` bigint DEFAULT NULL COMMENT '用户编号',
  `model_id` bigint DEFAULT NULL COMMENT '模型编号',
  `model_name` varchar(64) NOT NULL DEFAULT '' COMMENT '模型名字，冗余 getName()',
  `platform` varchar(32) DEFAULT NULL COMMENT '平台，冗余 getPlatform()',
  `model` varchar(255) NOT NULL DEFAULT '' COMMENT '模型标识，冗余 getModel()',
  `file_name` varchar(255) NOT NULL DEFAULT '' COMMENT '图片文件名',
  `image_url` varchar(1024) DEFAULT NULL COMMENT '图片文件地址',
  `status` tinyint DEFAULT NULL COMMENT '识别状态',
  `original_text` longtext NULL COMMENT '识别出的原文；图片中没有文字时为空字符串',
  `edited_text` longtext NULL,
  `error_message` varchar(1024) DEFAULT NULL COMMENT '失败原因',
  `duration` int DEFAULT NULL COMMENT '识别耗时，单位：毫秒',
  `creator` varchar(64) DEFAULT '' COMMENT '创建者',
  `create_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `updater` varchar(64) DEFAULT '' COMMENT '更新者',
  `update_time` datetime NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `deleted` bit(1) NOT NULL DEFAULT b'0' COMMENT '是否删除',
  `tenant_id` bigint NOT NULL DEFAULT 0 COMMENT '租户编号',
  PRIMARY KEY (`id`)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci COMMENT = 'AI 文字识别';

SET FOREIGN_KEY_CHECKS = 1;
