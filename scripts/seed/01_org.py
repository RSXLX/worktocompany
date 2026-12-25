"""组织基础：公司、部门、岗位、账号、角色权限、站内信模板。

其余脚本都依赖这一步。可以重复执行：已有的部门、岗位、账号、角色只更新有变化的字段，编号不变。
"""
import datetime as dt

import lib
from lib import api, log, one, rows, sql

COMPANY = '示例科技'
ADMIN = 1  # 上游的超级管理员账号，保留编号
ROOT_DEPT = 100  # 上游的根部门，保留编号

# 部门：名称, 上级, 负责人, 邮箱
DEPTS = [
    (COMPANY, None, 'chenyu', 'contact'),
    ('产品设计部', COMPANY, 'zhouyining', 'design'),
    ('技术研发部', COMPANY, 'guomingyuan', 'tech'),
    ('前端组', '技术研发部', 'shenzhixing', 'frontend'),
    ('后端组', '技术研发部', 'guomingyuan', 'backend'),
    ('测试组', '技术研发部', 'luoxiaoman', 'qa'),
    ('市场部', COMPANY, 'xutang', 'marketing'),
    ('销售部', COMPANY, 'luchuan', 'sales'),
    ('客户成功部', COMPANY, 'chengan', 'success'),
    ('人事行政部', COMPANY, 'songhe', 'hr'),
    ('财务部', COMPANY, 'tangke', 'finance'),
]

# 岗位：名称, 编码（顺序就是显示顺序）
POSTS = [
    ('总经理', 'general-manager'), ('系统管理员', 'system-admin'),
    ('产品总监', 'product-director'), ('产品经理', 'product-manager'),
    ('交互设计师', 'interaction-designer'), ('视觉设计师', 'visual-designer'),
    ('技术总监', 'technical-director'), ('前端负责人', 'frontend-lead'), ('前端工程师', 'frontend-engineer'),
    ('后端工程师', 'backend-engineer'), ('运维工程师', 'operations-engineer'),
    ('测试负责人', 'qa-lead'), ('测试工程师', 'qa-engineer'),
    ('市场经理', 'marketing-manager'), ('内容运营', 'content-operator'), ('品牌设计', 'brand-designer'),
    ('销售总监', 'sales-director'), ('客户经理', 'account-manager'),
    ('客户成功经理', 'success-manager'), ('客户成功专员', 'success-specialist'),
    ('人事经理', 'hr-manager'), ('行政专员', 'admin-specialist'),
    ('财务经理', 'finance-manager'), ('会计', 'accountant'),
]

MALE, FEMALE = 1, 2
# 账号：用户名, 姓名, 性别, 部门, 岗位, 角色, 入职距今天数（账号创建时间）
PEOPLE = [
    # CRM 代码只认 crm_admin 这个角色编码，不认超级管理员；不给林晓的话，她在 CRM 里看不到任何人的客户
    ('admin', '林晓', FEMALE, '人事行政部', '系统管理员', ['超级管理员', 'CRM 管理员'], 1310),
    ('chenyu', '陈屿', MALE, COMPANY, '总经理', ['管理层'], 1580),
    ('zhouyining', '周以宁', FEMALE, '产品设计部', '产品总监', ['部门主管'], 1490),
    ('guomingyuan', '顾明远', MALE, '后端组', '技术总监', ['部门主管'], 1560),
    ('shenzhixing', '沈知行', MALE, '前端组', '前端负责人', ['部门主管'], 1190),
    ('luoxiaoman', '罗小满', FEMALE, '测试组', '测试负责人', ['部门主管'], 1060),
    ('xutang', '许棠', FEMALE, '市场部', '市场经理', ['部门主管', '商城运营'], 1240),
    # 销售总监要打开 CRM 审批合同、分配公海客户，所以在部门主管之外再给 CRM 管理员
    ('luchuan', '陆川', MALE, '销售部', '销售总监', ['部门主管', 'CRM 管理员'], 1380),
    ('chengan', '程安', MALE, '客户成功部', '客户成功经理', ['部门主管', '商城运营'], 1130),
    ('songhe', '宋禾', FEMALE, '人事行政部', '人事经理', ['部门主管', '人事'], 1455),
    ('tangke', '唐可', FEMALE, '财务部', '财务经理', ['部门主管', '财务', '进销存'], 1440),
    ('jiangwen', '江雯', FEMALE, '产品设计部', '产品经理', ['普通员工'], 980),
    ('hesiyu', '何思雨', FEMALE, '产品设计部', '交互设计师', ['普通员工'], 840),
    ('bailu', '白鹭', FEMALE, '产品设计部', '视觉设计师', ['普通员工'], 520),
    ('fangzhou', '方舟', MALE, '前端组', '前端工程师', ['普通员工'], 735),
    ('yejun', '叶钧', MALE, '前端组', '前端工程师', ['普通员工'], 75),
    ('linyichen', '林一辰', MALE, '后端组', '后端工程师', ['普通员工'], 930),
    ('hanfei', '韩霏', FEMALE, '后端组', '后端工程师', ['普通员工'], 330),
    ('mengqiu', '孟秋', MALE, '后端组', '运维工程师', ['普通员工'], 690),
    ('suqing', '苏晴', FEMALE, '测试组', '测试工程师', ['普通员工'], 640),
    ('duheng', '杜衡', MALE, '市场部', '内容运营', ['普通员工', '商城运营'], 585),
    ('panyue', '潘越', MALE, '市场部', '品牌设计', ['普通员工'], 240),
    ('gaoyang', '高扬', MALE, '销售部', '客户经理', ['普通员工', '销售'], 905),
    ('weiran', '魏然', MALE, '销售部', '客户经理', ['普通员工', '销售'], 470),
    ('qinzhu', '秦竹', FEMALE, '客户成功部', '客户成功专员', ['普通员工', '商城运营'], 160),
    ('zhaoheng', '赵珩', MALE, '人事行政部', '行政专员', ['普通员工', '人事', '进销存', '商城运营'], 415),
    ('yaolan', '姚岚', FEMALE, '财务部', '会计', ['普通员工', '财务', '进销存'], 790),
]

# ---------- 角色与菜单 ----------

# 页面要用、但上游只挂在管理页面下面的查询权限。补成普通页面下的按钮，避免为了它放出整个系统管理菜单
EXTRA_BUTTONS = [
    # 上级菜单, 名称, 权限标识
    (8201, '选择同事', 'system:user:query'),  # 任务、日程、会议、项目的选人弹窗
    (8201, '查看公司公告', 'system:notice:query'),  # 首页的公司公告
    (12919, '查看套红模板', 'oa:officialdoc-template:query'),  # 起草公文时套用模板
    (566, '查看产品分类', 'crm:product-category:query'),  # 商机、合同里选产品
    (1944, '查看账套', 'fms:config:account-set:query'),  # 财务报表要先知道当前账套
]

# “编号 名称”，按编号取，名称只是给人看的；trees 连同下级和按钮一起给，only 只给这一项。上级目录自动补上。
# 上面补的按钮编号不固定，写成“上级编号 按钮名称”
SELF_SERVICE = {
    'trees': [
        # 日常办公
        '8201 工作台', '8270 我的考勤', '8304 我发布的', '8305 我的任务', '8210 日程管理', '8225 计划管理',
        '8351 我的汇报', '8230 笔记管理', '8240 通讯录', '8260 讨论区', '8349 收件箱', '8341 我的邮箱账号',
        '8390 企业云盘', '12927 流程管理', '12906 领用申请', '8364 用印申请', '8374 用车申请', '8382 还车申请',
        '8450 出差管理', '12802 会议室预定',
        # 审批流程、人力资源的员工端
        '163 审批中心', '1614 HRM 员工端',
        # 项目管理
        '8040 工作台', '8020 我的项目', '8081 归档项目', '8082 项目回收站', '8010 项目分组',
        '8050 知识库', '8092 文档搜索', '8093 文档标签', '8060 我的关注', '8070 最近使用', '8091 回收站',
    ],
    # 收到的公告：能读、能移除，不能转发（转发是主管的事）
    'only': ['8320 我收到的', '8322 公告已读', '8323 公告移除'],
}
TEAM = {
    'trees': [
        '8280 考勤记录', '8290 考勤报表', '8310 我发布的', '8320 我收到的', '8226 计划报表', '8352 汇报统计',
        '12919 公文发文', '12923 公文收文', '1612 团队工作台',
    ],
    'only': [],
}
REPORTS = {
    'trees': ['735 待办事项', '594 数据统计', '1944 首页', '1610 HR 工作台', '1524 月度汇总'],
    'only': [
        # CRM 只看不改
        '487 线索管理', '488 线索查询', '474 客户管理', '475 客户查询', '499 联系人管理', '500 联系人查询',
        '580 客户公海', '493 商机管理', '494 商机查询', '481 合同管理', '482 合同查询',
        '505 回款管理', '506 回款管理查询', '511 回款计划', '512 回款计划查询',
        '566 产品管理', '567 产品查询', '566 查看产品分类',
        # 财务报表：查询、导出、打印，不能改公式
        '1988 资产负债表', '1989 资产负债表查询', '1991 资产负债表导出', '1992 资产负债表打印',
        '1993 利润表', '1994 利润表查询', '1996 利润表导出', '1997 利润表打印',
        '1998 现金流量表', '1999 现金流量表查询', '2001 现金流量表导出', '2002 现金流量表打印',
    ],
}
# 角色：名称, 编码, 说明, 菜单组。人事、财务、销售只含专业模块，和普通员工或部门主管叠加使用
ROLES = [
    ('管理层', 'executive', '公司管理层：团队页面，以及客户、财务、人事报表的只读权限', [SELF_SERVICE, TEAM, REPORTS]),
    ('部门主管', 'dept_manager', '部门负责人：自助办公，加上本部门的考勤、汇报、公告和公文', [SELF_SERVICE, TEAM]),
    ('普通员工', 'common', '所有员工的自助办公：审批、考勤、假勤、报销、项目、知识库、员工端', [SELF_SERVICE]),
    ('人事', 'hr', '人事与行政：HRM 全部功能，以及用品、印章、车辆、会议室、公文的台账', [{
        'trees': ['1476 人力资源', '8310 我发布的', '12901 办公用品信息', '12910 领用发放', '8363 印章信息',
                  '8373 车辆信息', '12801 会议室信息', '12913 公文管理'],
        'only': [],
    }]),
    ('财务', 'finance', '财务：FMS 全部功能', [{'trees': ['1894 财务管理'], 'only': []}]),
    ('销售', 'sales', '客户经理：CRM 的客户、商机、合同、回款，不含系统配置和公海分配', [{
        'trees': ['735 待办事项', '487 线索管理', '474 客户管理', '499 联系人管理', '493 商机管理', '481 合同管理',
                  '505 回款管理', '511 回款计划', '566 产品管理', '594 数据统计'],
        'only': ['580 客户公海', '774 领取公海客户'],
    }]),
    ('进销存', 'erp', '采购、仓库和财务：进销存全部功能', [{'trees': ['597 进销存'], 'only': []}]),
    ('商城运营', 'mall_operator', '商城运营和门店核销：商城、会员、支付、公众号', [{
        'trees': ['449 商城', '373 会员中心', '114 支付管理', '272 公众号'],
        'only': [],
    }]),
    ('CRM 管理员', 'crm_admin', 'CRM 全部功能和全部客户数据，含系统配置', [{'trees': ['480 客户管理'], 'only': []}]),
]
# 数据范围一律“全部”（1）。这条规则只过滤 system_users 和 system_dept 两张表，收窄之后选人、选部门和
# 部门名称都会缺失；业务数据的范围由各模块按“本人 / 所负责部门”自己判断，不靠它
DATA_SCOPE_ALL = 1

# ---------- 站内信模板 ----------

# 代码按编码取模板，取不到就报错，发工资条、绩效流转、日程提醒都会失败
NOTIFY_TEMPLATES = [
    # 编码, 名称, 发送人, 内容
    ('oa_schedule_reminder', '日程开始提醒', '日程助手', '日程“{scheduleTitle}”将于 {startTime} 开始，请提前安排好时间。'),
    ('oa_meeting_room_booking_reminder', '会议开始提醒', '会议助手',
     '会议“{title}”将于 {startTime} 在{roomName}（{location}）开始，请准时参加。'),
    ('pms_work_item_assigned', '工作项指派通知', '项目助手', '项目“{projectName}”的工作项 #{serialNumber}“{workItemName}”已指派给你。'),
    ('pms_knowledge_document_shared', '知识文档分享通知', '知识库', '有同事把文档“{documentTitle}”分享给你，可在知识库中查看。'),
    ('hrm_recruit_interview_arranged', '面试安排通知', '人事助手',
     '候选人{candidateName}的第 {stageNumber} 轮面试安排在 {interviewTime}，请提前查看简历。'),
    ('hrm_employee_opened', '员工端开通通知', '人事助手', '{employeeName}，你的员工端已开通，可以查看个人档案、考勤、社保和工资条。'),
    ('hrm_employee_archive_fill', '填写员工档案通知', '人事助手', '{employeeName}，请在员工端补充个人档案，填写后由人事核对。'),
    ('hrm_insurance_month_record_created', '月度社保表生成通知', '人事助手',
     '{employeeName}，你 {year} 年 {month} 月的社保记录已生成，可在“我的社保”中查看。'),
    ('hrm_performance_task_pending', '绩效待办通知', '人事助手', '绩效计划“{planName}”的“{stageName}”等待你处理。'),
    ('hrm_performance_process_result', '绩效处理结果通知', '人事助手', '绩效计划“{planName}”的“{actionName}”有了结果：{result}'),
    # 有意不写实发金额：站内信会在首页和消息列表里直接显示
    ('hrm_salary_slip_sent', '工资条发放通知', '人事助手', '{employeeName}，你 {year} 年 {month} 月的工资条已发放，请在“我的工资条”中查看并确认。'),
]

def run(ctx):
    stop_outgoing()
    posts = seed_posts()
    depts = seed_depts()
    seed_users(posts, depts)
    lib.forget()
    set_leaders(depts)
    seed_menus()
    seed_roles()
    seed_notify_templates()
    set_history()
    rename_company()
    lib.forget()
    log(f'部门 {len(DEPTS)} 个，岗位 {len(POSTS)} 个，账号 {len(PEOPLE)} 个，角色 {len(ROLES)} 个')


def stop_outgoing():
    """关掉会把数据发到上游的通道：短信渠道（审批会发短信）和文件存储。"""
    count = sql('UPDATE system_sms_channel SET status = 1 WHERE status = 0')
    if count:
        log(f'停用 {count} 个短信渠道，审批短信只记日志、不外发')
    master = one('SELECT id, config FROM infra_file_config WHERE master = 1 AND deleted = 0')
    if not master or 'iocoder.cn' in master['config']:  # 上游的对象存储域名
        local = one('SELECT id FROM infra_file_config WHERE storage = 1 AND deleted = 0 ORDER BY id')
        api('admin', 'PUT', f'/infra/file-config/update-master?id={local["id"]}')
        log(f'文件存储改为数据库（配置 {local["id"]}）')


def save(path, wanted, current):
    """有编号且有变化就更新，没有就新增；返回编号。"""
    if current is None:
        return api('admin', 'POST', f'{path}/create', wanted)
    if any(current.get(key) != value for key, value in wanted.items()):
        api('admin', 'PUT', f'{path}/update', {'id': current['id'], **wanted})
    return current['id']


def seed_posts():
    """岗位，返回 {名称: 编号}。"""
    current = {row['code']: row for row in api('admin', 'GET', '/system/post/page', {'pageSize': 100})['list']}
    return {
        name: save('/system/post', {'name': name, 'code': code, 'sort': sort, 'status': 0}, current.get(code))
        for sort, (name, code) in enumerate(POSTS, 1)
    }


def seed_depts():
    """部门树（先不设负责人），返回 {名称: 编号}。"""
    current = {row['name']: row for row in api('admin', 'GET', '/system/dept/list')}
    current.setdefault(COMPANY, next((row for row in current.values() if row['id'] == ROOT_DEPT), None))
    numbers = {}
    for sort, (name, parent, _, mailbox) in enumerate(DEPTS):
        wanted = {'name': name, 'parentId': numbers[parent] if parent else 0, 'sort': sort, 'status': 0,
                  'email': f'{mailbox}@example.com', 'phone': mobile(DEPTS[sort][2])}
        numbers[name] = save('/system/dept', wanted, current.get(name))
    return numbers


def mobile(username):
    """演示手机号：1990000 加四位序号。"""
    number = next(i for i, row in enumerate(PEOPLE, 1) if row[0] == username)
    return f'1990000{1000 + number}'


def seed_users(posts, depts):
    """账号。已有的只更新资料；口令只在新建时，或指定了 DEMO_PASSWORD 时设置。"""
    current = {row['username']: row for row in api('admin', 'GET', '/system/user/page', {'pageSize': 200})['list']}
    for username, name, sex, dept, post, _, _ in PEOPLE:
        mailbox = 'linxiao' if username == 'admin' else username
        wanted = {'username': username, 'nickname': name, 'sex': sex, 'deptId': depts[dept], 'postIds': [posts[post]],
                  'mobile': mobile(username), 'email': f'{mailbox}@example.com', 'remark': ''}
        row = current.get(username)
        if row is None:
            save('/system/user', {**wanted, 'password': lib.PASSWORD}, None)
            continue
        if username == 'admin':
            wanted['avatar'] = ''  # 上游头像是外部地址
        save('/system/user', wanted, row)
        if lib.PASSWORD != lib.INITIAL_PASSWORD:
            api('admin', 'PUT', '/system/user/update-password', {'id': row['id'], 'password': lib.PASSWORD})


def set_leaders(depts):
    """部门负责人：审批、团队页面、CRM 下属数据都按它判断。"""
    current = {row['id']: row for row in api('admin', 'GET', '/system/dept/list')}
    for name, _, leader, _ in DEPTS:
        row = current[depts[name]]
        if row.get('leaderUserId') != lib.user_id(leader):
            fields = ('id', 'name', 'parentId', 'sort', 'phone', 'email', 'status')
            api('admin', 'PUT', '/system/dept/update',
                {**{key: row.get(key) for key in fields}, 'leaderUserId': lib.user_id(leader)})


def seed_menus():
    """补几个查询按钮。"""
    current = {(row['parentId'], row['permission']) for row in api('admin', 'GET', '/system/menu/list')}
    for parent, name, permission in EXTRA_BUTTONS:
        if (parent, permission) not in current:
            api('admin', 'POST', '/system/menu/create', {
                'name': name, 'permission': permission, 'type': 3, 'sort': 90, 'parentId': parent, 'status': 0,
                'path': '', 'icon': '', 'component': '', 'componentName': ''})


def role_menus(groups, menus):
    """把“编号 名称”展开成菜单编号集合，带上全部上级。"""
    children = {}
    for menu in menus.values():
        children.setdefault(menu['parentId'], []).append(menu['id'])
    extra = {f'{parent} {name}': next(m['id'] for m in menus.values() if (m['parentId'], m['permission']) == (parent, code))
             for parent, name, code in EXTRA_BUTTONS}
    picked = set()

    def add(number, deep):
        picked.add(number)
        for child in children.get(number, []) if deep else []:
            add(child, True)

    for group in groups:
        for deep, entries in ((True, group['trees']), (False, group['only'])):
            for entry in entries:
                number = extra.get(entry) or int(entry.split(' ')[0])
                lib.check(number in menus, f'角色菜单不存在：{entry}')
                add(number, deep)
    for number in list(picked):
        while menus[number]['parentId']:
            number = menus[number]['parentId']
            picked.add(number)
    return picked


def seed_roles():
    """角色、菜单权限、数据范围，以及每个账号的角色。"""
    menus = {row['id']: row for row in api('admin', 'GET', '/system/menu/list')}
    current = {row['code']: row for row in api('admin', 'GET', '/system/role/page', {'pageSize': 100})['list']}
    numbers = {'超级管理员': current['super_admin']['id']}
    for sort, (name, code, remark, groups) in enumerate(ROLES, 2):
        row = current.get(code)
        builtin = row and row['type'] == 1
        if builtin:
            # 上游的内置角色不允许用接口改名、改数据范围；先放开，改完再恢复。走接口是为了让缓存同时失效
            sql('UPDATE system_role SET type = 2 WHERE id = %s', row['id'])
        try:
            wanted = {'name': name, 'code': code, 'sort': sort, 'status': 0, 'remark': remark}
            number = numbers[name] = save('/system/role', wanted, row)
            if row is None or row['dataScope'] != DATA_SCOPE_ALL:
                api('admin', 'POST', '/system/permission/assign-role-data-scope',
                    {'roleId': number, 'dataScope': DATA_SCOPE_ALL, 'dataScopeDeptIds': []})
        finally:
            if builtin:
                sql('UPDATE system_role SET type = 1 WHERE id = %s', row['id'])
        granted = role_menus(groups, menus)
        api('admin', 'POST', '/system/permission/assign-role-menu', {'roleId': number, 'menuIds': sorted(granted)})
        pages = sum(1 for menu in granted if menus[menu]['type'] == 2)
        log(f'角色 {name}（{number}）：{pages} 个页面，共 {len(granted)} 项菜单权限')
    for username, _, _, _, _, names, _ in PEOPLE:
        api('admin', 'POST', '/system/permission/assign-user-role',
            {'userId': lib.user_id(username), 'roleIds': [numbers[name] for name in names]})


def seed_notify_templates():
    """站内信模板。"""
    current = {row['code']: row
               for row in api('admin', 'GET', '/system/notify-template/page', {'pageSize': 200})['list']}
    for code, name, sender, content in NOTIFY_TEMPLATES:
        save('/system/notify-template', {'code': code, 'name': name, 'nickname': sender, 'content': content,
                                         'type': 2, 'status': 0, 'remark': ''}, current.get(code))


def set_history():
    """把创建时间改到过去：账号按入职日期，组织架构按公司成立日期。"""
    founded = lib.at(lib.next_workday(lib.day(-1600)), '10:00')
    by_admin = str(ADMIN)
    names = tuple(name for name, _, _, _ in DEPTS)
    codes = tuple(code for _, code in POSTS)
    roles = tuple(code for _, code, _, _ in ROLES)
    sql('UPDATE system_dept SET create_time = %s, creator = %s WHERE tenant_id = 1 AND name IN %s', founded, by_admin,
        names)
    sql('UPDATE system_post SET create_time = %s, creator = %s WHERE tenant_id = 1 AND code IN %s',
        founded + dt.timedelta(minutes=20), by_admin, codes)
    sql('UPDATE system_role SET create_time = %s, creator = %s WHERE tenant_id = 1 AND code IN %s',
        founded + dt.timedelta(minutes=45), by_admin, roles + ('super_admin',))
    for index, (username, _, _, _, _, _, days) in enumerate(PEOPLE):
        joined = lib.at(lib.next_workday(lib.day(-days - 1)), f'09:{10 + index:02d}')
        sql('UPDATE system_users SET create_time = %s WHERE id = %s', joined, lib.user_id(username))


def rename_company():
    """公司名。租户 1 用的是系统套餐，接口不允许修改，只能写库。"""
    sql('''UPDATE system_tenant SET name = %s, contact_user_id = %s, contact_name = %s, contact_mobile = %s,
               websites = 'localhost:5173,127.0.0.1:5173', create_time = %s, updater = %s WHERE id = 1''',
        COMPANY, ADMIN, PEOPLE[0][1], mobile('admin'), lib.at(lib.next_workday(lib.day(-1600)), '09:30'), str(ADMIN))
