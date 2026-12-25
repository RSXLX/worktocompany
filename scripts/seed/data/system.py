"""系统消息的内容：公告、站内信模板和站内信、操作日志、登录习惯。由 50_fms_im_system.py 读取。

日期写法和聊天数据相同：-3 是三个工作日前，d-40 是 40 天前（休息日往前取工作日），{sat_date}、{+2_date} 会换成带星期的日期。
正文里 # 开头是小标题，- 开头是列表。
"""

# ========== 公告 ==========

# (标题, 类型 1 通知 2 公告, 状态 0 开启 1 关闭, 发布时间, 发布人, 正文)。只写和系统有关的事，行政和业务通知在 OA 公告里
NOTICES = [
    ('维护期间系统只读，请提前保存', 1, 0, '-1 11:20', 'mengqiu', '''
{sat_date}22:00 到次日 00:30 做数据库维护，这段时间可以登录和查看，不能提交。
# 受影响的操作
- 发起和处理审批
- 上传文件、编辑文档
- 移动端打卡
正在填写的单子请在 21:50 前保存为草稿。维护结束后，值班同事会在全员群里说一声。'''),
    ('首页待办将在 {+2_date}更新', 1, 0, '-2 14:10', 'jiangwen', '''
更新后，待办按紧急程度排列：超时的在最前面，其次是今天到期的。
升级在 19:30 开始，大约 20 分钟，期间首页和审批会短暂打不开。
不需要做任何设置，刷新页面就能看到新的顺序。'''),
    ('导出改为排队执行', 1, 0, '-5 10:15', 'mengqiu', '''
超过 5,000 行的导出会先进入队列，完成后用站内信通知你。
- 同一时间每人最多排 3 个任务
- 文件保留 7 天，过期需要重新导出
- 数据量小的导出和以前一样，直接下载'''),
    ('异地登录会收到提醒', 1, 0, '-7 16:30', 'mengqiu', '''
账号在新的设备上登录时，系统会发一条站内信，写明时间和设备。
如果不是你本人操作，请立刻修改密码，并联系孟秋。'''),
    ('文档可以评论和打标签', 2, 0, '-8 10:05', 'jiangwen', '''
打开文档，在正文下方可以评论，@ 同事后对方会收到提醒。
每篇文档最多 5 个标签，搜索时可以按标签筛选。'''),
    ('全局搜索上线', 2, 0, '-18 10:30', 'jiangwen', '''
顶部的搜索框现在可以同时查审批、文档和人员，结果按类型分组。
只会显示你有权限查看的内容。'''),
    ('离职和转岗的账号处理', 2, 0, 'd-34 15:00', 'admin', '''
# 离职
最后工作日 18:00 停用账号。停用前，请由部门负责人在系统里指定交接人，未办结的审批会转给他。
# 转岗
人事在组织架构里调整部门后，菜单权限第二天生效。如果还能看到原部门的数据，请告诉林晓。'''),
    ('单个附件不超过 16 MB', 1, 0, 'd-41 09:50', 'mengqiu', '''
审批、报销和聊天里的附件，单个文件最大 16 MB，一次上传合计不超过 32 MB。
扫描件建议选 200 dpi，十页左右约 3 MB。视频请先放到云盘，再粘贴链接。'''),
    ('建议使用的浏览器', 1, 0, 'd-52 14:20', 'mengqiu', '''
推荐 Chrome、Edge 或 Safari 的最近两个大版本。
版本太旧时，表格可能显示不全，签名板也无法使用。更新方法可以在帮助中心搜索“浏览器”。'''),
    ('审批可以批量处理', 2, 0, 'd-63 11:00', 'jiangwen', '''
在“我的待办”里勾选多条后，可以一起通过。
金额超过 1 万元的单子仍需要逐条打开确认。'''),
    ('登录密码的新规则', 1, 0, 'd-75 09:40', 'mengqiu', '''
- 至少 10 位，同时包含字母和数字
- 不能和最近 3 次用过的相同
- 半年更换一次，到期前 7 天会收到提醒
忘记密码时联系孟秋重置，请不要请同事代为登录。'''),
    ('长假期间的系统值守', 1, 0, 'd-88 16:00', 'mengqiu', '''
放假期间系统照常使用，每天 9:00 到 18:00 有一名后端同事在线。
影响使用的问题请打值守电话，其他建议在假期后统一回复。'''),
    ('移动端支持下拉刷新和离线草稿', 2, 0, 'd-104 10:20', 'jiangwen', '''
没有网络时填写的内容会保存在手机里，恢复网络后可以继续提交。
请把应用更新到最新版本。'''),
    ('旧版登录页即将停用', 1, 1, 'd-131 09:30', 'mengqiu', '''
收藏了旧地址的同事，请改用新的登录页。旧地址会保留两周，之后自动跳转。'''),
    ('机房年度巡检', 1, 1, 'd-158 15:10', 'mengqiu', '''
巡检当天 12:00 到 13:00，内网下载会变慢，其他功能不受影响。'''),
]

# ========== 站内信 ==========

# (编码, 名称, 类型 1 通知公告 2 系统消息, 发送人, 内容, 状态, 备注)
TEMPLATES = [
    ('system_maintenance_notice', '系统维护通知', 1, '系统通知', '系统将于 {startTime} 维护，预计{endTime} 前结束，期间只能查看。', 0, '维护前两个工作日发送给全员'),
    ('system_password_expire', '密码到期提醒', 2, '账号助手', '你的登录密码将在 {days} 天后到期，请到个人中心修改。', 0, '到期前 7 天发送'),
    ('system_new_device_login', '新设备登录提醒', 2, '账号助手', '你的账号于 {loginTime} 在新设备（{device}）上登录。如果不是本人操作，请立即修改密码。', 0, '首次使用某台设备登录时发送'),
    ('system_role_changed', '权限变更通知', 2, '账号助手', '{operatorName}调整了你的权限：{change}。重新登录后生效。', 0, None),
    ('system_export_finished', '导出完成通知', 2, '系统通知', '“{fileName}”已导出完成，共 {count} 行，文件保留 7 天。', 0, '超过 5,000 行的导出使用'),
    ('fms_voucher_review_pending', '凭证待审核提醒', 2, '财务助手', '{month}还有 {count} 张凭证等待审核。', 0, '每周五下午发送给审核人'),
    ('fms_period_closed', '月度结账通知', 1, '财务助手', '{month}已结账，报表可以查看。如需调整，请先联系唐可反结账。', 0, None),
    ('im_group_request_pending', '入群申请提醒', 2, '群助手', '{userName}申请加入“{groupName}”，请在群设置里处理。', 0, '发送给群主和管理员'),
    ('system_storage_quota', '云盘空间不足提醒', 2, '系统通知', '你的云盘已使用 {percent}，请清理不再需要的文件。', 1, '等云盘配额上线后启用'),
]

LAST_MONTH, MONTH_BEFORE = '{last_month}', '{month_before}'

# (时间, 编码, 接收人，* 是全员, 参数, 还没读的人)
MESSAGES = [
    ('-29 09:00', 'system_password_expire', 'xutang bailu', {'days': '7'}, ''),
    ('-27 14:12', 'system_export_finished', 'gaoyang', {'fileName': '客户跟进记录', 'count': '6,214'}, ''),
    ('-24 16:05', 'system_role_changed', 'yejun', {'operatorName': '林晓', 'change': '增加项目管理的编辑权限'}, ''),
    ('-22 10:18', 'system_new_device_login', 'luchuan', {'loginTime': '10:18', 'device': 'Edge，Windows'}, ''),
    ('-19 15:40', 'system_export_finished', 'yaolan', {'fileName': '应收账款明细账', 'count': '5,380'}, ''),
    ('-17 09:00', 'system_password_expire', 'admin gaoyang', {'days': '7'}, ''),
    ('-16 11:25', 'fms_period_closed', 'admin chenyu yaolan luchuan', {'month': MONTH_BEFORE}, ''),
    ('-15 17:00', 'fms_voucher_review_pending', 'tangke', {'month': LAST_MONTH, 'count': '9'}, ''),
    ('-7 10:12', 'im_group_request_pending', 'admin', {'userName': '何思雨', 'groupName': '四楼搬迁小组'}, ''),
    ('-12 09:00', 'system_password_expire', 'suqing weiran', {'days': '7'}, 'weiran'),
    ('-11 13:46', 'system_new_device_login', 'songhe', {'loginTime': '13:46', 'device': 'Safari，iPhone'}, ''),
    ('-10 17:00', 'fms_voucher_review_pending', 'tangke', {'month': LAST_MONTH, 'count': '5'}, ''),
    ('-9 16:22', 'system_export_finished', 'admin', {'fileName': '全员考勤月报', 'count': '5,732'}, ''),
    ('-8 11:08', 'system_role_changed', 'qinzhu', {'operatorName': '林晓', 'change': '增加知识库的管理权限'}, ''),
    ('-7 08:52', 'system_new_device_login', 'guomingyuan', {'loginTime': '08:52', 'device': 'Chrome，macOS'}, ''),
    ('-6 14:35', 'system_export_finished', 'luchuan', {'fileName': '合同与回款明细', 'count': '7,065'}, ''),
    ('-5 17:00', 'fms_voucher_review_pending', 'tangke', {'month': LAST_MONTH, 'count': '3'}, ''),
    ('-4 09:00', 'system_password_expire', 'zhaoheng hesiyu', {'days': '7'}, 'hesiyu'),
    ('-3 15:16', 'system_new_device_login', 'admin', {'loginTime': '15:16', 'device': 'Edge，Windows'}, ''),
    ('-2 10:00', 'system_maintenance_notice', '*', {'startTime': '{sat_date}22:00', 'endTime': '次日 00:30'},
     'admin gaoyang duheng weiran hanfei'),
    ('-1 15:20', 'im_group_request_pending', 'admin', {'userName': '潘越', 'groupName': '四楼搬迁小组'}, 'admin'),
    ('0 10:12', 'system_export_finished', 'admin tangke', {'fileName': '部门费用明细', 'count': '5,146'}, 'admin tangke'),
    ('0 11:03', 'system_role_changed', 'panyue', {'operatorName': '林晓', 'change': '增加会议室台账的查看权限'}, 'panyue'),
    ('0 10:42', 'im_group_request_pending', 'chengan', {'userName': '韩霏', 'groupName': '客户问题响应'}, 'chengan'),
    ('0 17:00', 'fms_voucher_review_pending', 'tangke', {'month': LAST_MONTH, 'count': '3'}, 'tangke'),
]

# ========== 操作日志 ==========

# (时间, 操作人, 类型, 动作, 对象用户名或角色编码, 内容)
OPERATIONS = [
    ('d-172 10:12', 'admin', '用户', '更新用户', 'panyue', '更新了用户【潘越】: 【手机号码】从【19900000199】修改为【{mobile}】'),
    ('d-150 14:30', 'admin', '用户', '重置用户密码', 'bailu', '重置了用户【白鹭】的密码'),
    ('d-121 09:46', 'admin', '角色', '更新角色', 'dept_manager', '更新了角色【部门主管】: 【备注】从【部门负责人】修改为【部门负责人：自助办公，加上本部门的考勤、汇报、公告和公文】'),
    ('d-96 16:08', 'admin', '用户', '更新用户', 'qinzhu', '更新了用户【秦竹】: 【备注】从【空】修改为【负责维护常见问题】'),
    ('d-73 11:20', 'mengqiu', '用户', '重置用户密码', 'gaoyang', '重置了用户【高扬】的密码'),
    ('d-58 15:51', 'admin', '角色', '更新角色', 'sales', '更新了角色【销售】: 【备注】从【客户经理】修改为【客户经理：CRM 的客户、商机、合同、回款，不含系统配置和公海分配】'),
    ('-24 16:04', 'admin', '用户', '更新用户', 'yejun', '更新了用户【叶钧】: 【备注】从【空】修改为【试用期，导师方舟】'),
    ('-20 09:35', 'mengqiu', '用户', '重置用户密码', 'xutang', '重置了用户【许棠】的密码'),
    ('-14 10:41', 'admin', '用户', '更新用户', 'zhaoheng', '更新了用户【赵珩】: 【备注】从【前台】修改为【前台、访客和快递】'),
    ('-12 14:22', 'mengqiu', '用户', '重置用户密码', 'suqing', '重置了用户【苏晴】的密码'),
    ('-8 11:07', 'admin', '用户', '更新用户', 'qinzhu', '更新了用户【秦竹】: 【备注】从【负责维护常见问题】修改为【维护常见问题和知识库】'),
    ('-6 13:58', 'admin', '角色', '更新角色', 'finance', '更新了角色【财务】: 【备注】从【财务管理】修改为【财务：FMS 全部功能】'),
    ('-4 10:26', 'mengqiu', '用户', '重置用户密码', 'hesiyu', '重置了用户【何思雨】的密码'),
    ('-1 16:33', 'admin', '用户', '更新用户', 'duheng', '更新了用户【杜衡】: 【手机号码】从【19900000188】修改为【{mobile}】'),
    ('0 11:02', 'admin', '用户', '更新用户', 'panyue', '更新了用户【潘越】: 【备注】从【空】修改为【借用搬迁平板车，可看会议室台账】'),
]

# ========== 设备 ==========

BROWSERS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36 Edg/143.0.0.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.1 Safari/605.1.15',
]
PHONES = [
    'Mozilla/5.0 (iPhone; CPU iPhone OS 18_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/26.1 Mobile/15E148 Safari/604.1',
    'Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Mobile Safari/537.36',
]
HOME_NETWORKS = ['203.0.113.', '198.51.100.', '192.0.2.']  # 文档专用网段，不对应真实地址

# 接口访问日志：(地址, 模块, 名称, 方法, 操作类型 0 其他 1 查询 2 新增 3 修改, 参数)
REQUESTS = [
    ('/admin-api/system/auth/get-permission-info', '管理后台 - 认证', '获取登录用户的权限信息', 'GET', 1, '{}'),
    ('/admin-api/bpm/task/todo-page', '管理后台 - 流程任务实例', '获取 Todo 待办任务分页', 'GET', 1, '{"query":{"pageNo":"1","pageSize":"10"}}'),
    ('/admin-api/system/notify-message/get-unread-count', '管理后台 - 我的站内信', '获得当前用户的未读站内信数量', 'GET', 1, '{}'),
    ('/admin-api/oa/announcement/my-page', '管理后台 - OA 公告', '获得我的公告分页', 'GET', 1, '{"query":{"pageNo":"1","pageSize":"5"}}'),
    ('/admin-api/system/notice/page', '管理后台 - 通知公告', '获取通知公告列表', 'GET', 1, '{"query":{"pageNo":"1","pageSize":"5","status":"0"}}'),
    ('/admin-api/im/message/private/pull', '管理后台 - 私聊消息', '拉取私聊消息', 'GET', 1, '{"query":{"minId":"0","size":"100"}}'),
    ('/admin-api/system/user/simple-list', '管理后台 - 用户', '获取用户精简信息列表', 'GET', 1, '{}'),
    ('/admin-api/system/notify-message/update-all-read', '管理后台 - 我的站内信', '标记所有站内信为已读', 'PUT', 3, '{}'),
]
