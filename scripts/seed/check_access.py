"""权限自检：每种角色登录一次，核对能看到的菜单、必须能用的接口和必须被拒绝的接口。

    python3 scripts/seed/check_access.py

不属于 run.py 的模块，改过 01_org.py 里的角色之后手工执行。环境变量见 lib.py。只查询，唯一的写入是第一次
打开项目和知识库时后端自动建的默认分组，结束时会删掉，所以不要和造数脚本同时执行。
"""
import sys

import lib
from lib import one, person, sql, user_id

MONTH = (lib.today().replace(day=1), lib.today())
PERIOD = {'startTime': lib.at(MONTH[0], '00:00'), 'endTime': lib.at(MONTH[1], '23:59')}

# 自助办公：每个账号都必须返回 0。路径后面写了参数的，页面打开时就会带上
SELF_SERVICE = [
    # 首页、消息、选人选部门、字典
    '/system/auth/get-permission-info', '/system/notify-message/get-unread-count', '/system/notify-message/my-page',
    '/system/notice/page', '/system/user/simple-list', '/system/user/page', '/system/user/profile/get',
    '/system/dept/simple-list', '/system/post/simple-list', '/system/dict-data/simple-list', '/system/area/tree',
    # 工作流程
    '/bpm/category/simple-list', '/bpm/process-definition/list?suspensionState=1', '/bpm/process-definition/simple-list',
    '/bpm/process-instance/my-page', '/bpm/task/todo-page', '/bpm/task/done-page', '/bpm/task/revision-page',
    '/bpm/process-instance/copy/page', '/bpm/user-group/simple-list',
    # OA：工作台、考勤、公告、任务、日程、计划、汇报、笔记、通讯录、讨论、邮箱、云盘
    '/oa/attendance/my-today-list', '/oa/attendance/my-page', '/oa/announcement/received-page', '/oa/task/published-page',
    '/oa/task/received-page', '/oa/task/get-completed-ranking', '/oa/task/get-status-count', '/oa/schedule/page',
    '/oa/schedule/my-page', '/oa/plan/page', '/oa/work-report/page', '/oa/note/my-page', '/oa/note/received-page',
    '/oa/note-category/list', '/oa/contact/my-page', '/oa/contact/received-page', '/oa/contact/shared-page',
    '/oa/contact-category/list', '/oa/discussion/page', '/oa/discussion/manage-page', '/oa/mail-account/list',
    '/oa/mail-provider/simple-list', '/oa/file-node/page?scope=my', '/oa/file-node/page?scope=shared',
    '/oa/file-node/get-storage', '/oa/file-node/directory-list',
    # OA：申请
    '/oa/leave-apply/page', '/oa/overtime-apply/page', '/oa/regular-apply/page', '/oa/resign-apply/page',
    '/oa/reimbursement/page', '/oa/supply-apply/page', '/oa/supply-item/select-page', '/oa/seal-apply/page',
    '/oa/seal-apply/seal-page', '/oa/vehicle-apply/page', '/oa/vehicle-apply/vehicle-page', '/oa/vehicle-return/page',
    '/oa/travel-apply/page', '/oa/travel-apply/approved-list', '/oa/travel-reimbursement/page',
    '/oa/meeting-room-booking/page', '/oa/meeting-room/bookable-page',
    # PMS
    '/pms/pm/workbench/count', '/pms/pm/workbench/work-item-page', '/pms/pm/workbench/iteration-page',
    '/pms/pm/project/page', '/pms/pm/project/favorite-list', '/pms/pm/project-group/list', '/pms/pm/work-item-label/list',
    '/pms/kb/library/page', '/pms/kb/group/list', '/pms/kb/document/search-page', '/pms/kb/document-label/list',
    '/pms/kb/favorite/page', '/pms/kb/view-record/recent-list', '/pms/kb/recycle/library-list',
    # 聊天
    '/im/friend/list', '/im/group/list', '/im/friend-request/list?limit=20', '/im/group-request/unhandled-list',
    '/im/face-pack/list', '/im/face-user-item/list',
    '/hrm/portal/employee/get-bind-status',
]
# 员工端：要先有 HRM 员工档案
PORTAL = [
    '/hrm/portal/employee/get', '/hrm/portal/employee/field-config/list', '/hrm/portal/insurance/record/list',
    '/hrm/portal/salary/slip/list', '/hrm/portal/salary/slip/unread-summary', '/hrm/portal/attendance/leave/list',
    f'/hrm/portal/home/calendar?startDate={MONTH[0]}&endDate={MONTH[1]}',
]
TEAM = ['/oa/attendance/page', '/oa/announcement/published-page', '/oa/officialdoc-send/page',
        '/oa/officialdoc-receive/page', '/hrm/home/team-statistics-summary',
        f'/hrm/home/team-calendar?startDate={MONTH[0]}&endDate={MONTH[1]}']
CRM = ['/crm/clue/page', '/crm/customer/page', '/crm/contact/page', '/crm/business/page', '/crm/contract/page',
       '/crm/receivable/page', '/crm/receivable-plan/page', '/crm/product/page', '/crm/product-category/list',
       '/crm/customer/today-contact-count', '/crm/contract/audit-count']
HRM = ['/hrm/home/hr-statistics-summary', '/hrm/employee/page', '/hrm/employee/status-count', '/hrm/recruit/post/page',
       '/hrm/recruit/candidate/page', '/hrm/attendance/group/page', '/hrm/attendance/clock/page', '/hrm/attendance/leave/page',
       '/hrm/insurance/month-record/list', '/hrm/performance/plan/page', '/hrm/salary/month-record/page',
       '/hrm/salary/employee-info/page', '/hrm/salary/slip-send-record/page', '/oa/supply-item/page', '/oa/supply-issue/page',
       '/oa/seal/page', '/oa/vehicle/page', '/oa/meeting-room/page', '/oa/officialdoc-template/page']

# 必须被拒绝。删除接口用不存在的编号 0：万一放行了也删不掉东西
SYSTEM = [
    '/system/menu/list', '/system/role/page', '/system/dept/list', '/system/post/page', '/system/tenant/page',
    '/system/dict-type/page', '/system/operate-log/page', '/system/login-log/page', '/system/oauth2-token/page',
    '/system/sms-channel/page', '/system/mail-account/page', '/system/notify-template/page', '/system/notify-message/page',
    '/infra/config/page', '/infra/file-config/page', '/infra/file/page', '/infra/job/page', '/infra/api-error-log/page',
    '/infra/codegen/table/page', '/infra/redis/get-monitor-info',
    '/bpm/form/page', '/bpm/category/page', '/bpm/user-group/page', '/bpm/process-instance/manager-page',
    '/bpm/task/manager-page',
    'DELETE /system/user/delete?id=0', 'DELETE /system/role/delete?id=0', 'DELETE /system/notice/delete?id=0',
    'DELETE /bpm/model/delete?id=0', 'DELETE /infra/file/delete?id=0',
]
OTHERS = ['/hrm/employee/page', '/hrm/salary/month-record/page', '/hrm/salary/employee-info/page', '/hrm/salary/group/page',
          '/hrm/insurance/month-record/list', '/hrm/performance/plan/page', '/hrm/attendance/leave/page',
          '/hrm/recruit/candidate/page', '/oa/supply-item/page', '/oa/seal/page', '/oa/vehicle/page', '/oa/meeting-room/page']
FMS = ['/fms/config/account-set/list']

# 菜单按路径和页面组件认，不按名称：名称会随界面改版调整
OFFICE = ['/bpm', '/oa', '/hrm', '/pms']
HR_PAGES = ['hrm/employee/', 'hrm/salary/', 'hrm/recruit/', 'hrm/insurance/', 'hrm/performance/', 'hrm/attendance/',
            'oa/supply/item/', 'oa/supply/issue/', 'oa/seal/index', 'oa/vehicle/index', 'oa/meetingroom/room/']
TEAM_PAGES = ['hrm/home/', 'oa/attendance/list/', 'oa/attendance/report/', 'oa/officialdoc/']
CONFIG_PAGES = ['system/', 'infra/', 'bpm/model/', 'bpm/form/', 'bpm/category/', 'bpm/group/', 'bpm/oa/',
                'bpm/process-expression/', 'bpm/process-listener/', 'bpm/process-instance/manager/', 'bpm/task/manager/']
CRM_CONFIG = ['crm/business/status/', 'crm/contract/config/', 'crm/customer/limit-config/', 'crm/customer/pool-config/',
              'crm/performance/config/']

# 账号, 一级菜单, 能用的接口, 要拒绝的接口, 不能出现的页面（组件路径的开头）
CASES = [
    ('fangzhou', OFFICE, [], SYSTEM + OTHERS + FMS + CRM[:4] + TEAM[2:5], CONFIG_PAGES + HR_PAGES + TEAM_PAGES),
    ('shenzhixing', OFFICE, TEAM, SYSTEM + OTHERS + FMS + CRM[:4], CONFIG_PAGES + HR_PAGES),
    ('songhe', OFFICE, TEAM + HRM, SYSTEM + FMS + CRM[:4], CONFIG_PAGES),
    ('zhaoheng', OFFICE, HRM, SYSTEM + FMS + CRM[:4], CONFIG_PAGES),
    ('tangke', OFFICE + ['/fms'], TEAM + FMS, SYSTEM + OTHERS + CRM[:4], CONFIG_PAGES + HR_PAGES),
    ('gaoyang', OFFICE + ['/crm'], CRM, SYSTEM + OTHERS + FMS, CONFIG_PAGES + CRM_CONFIG + HR_PAGES + TEAM_PAGES),
    ('luchuan', OFFICE + ['/crm'], CRM + TEAM, SYSTEM + OTHERS + FMS, CONFIG_PAGES + HR_PAGES),
    # 管理层能看考勤的月度汇总，其它人事页面不行
    ('chenyu', OFFICE + ['/crm', '/fms'], TEAM + CRM + FMS + HRM[:1], SYSTEM + OTHERS,
     CONFIG_PAGES + CRM_CONFIG + [page for page in HR_PAGES if page != 'hrm/attendance/']),
]


def call(user, target):
    """调用一个接口，返回 (状态码, 提示)。列表接口统一带上分页参数。"""
    method, path = target.split(' ') if ' ' in target else ('GET', target)
    reply = lib.api_raw(user, method, path, params={'pageNo': 1, 'pageSize': 10} if method == 'GET' else {})
    return reply.get('code'), reply.get('msg')


def pages(menus):
    for menu in menus:
        yield menu['name'], menu.get('component') or ''
        yield from pages(menu.get('children') or [])


def check(user, top, allowed, denied, hidden):
    """核对一个账号，返回问题列表。"""
    problems = []
    info = lib.api(user, 'GET', '/system/auth/get-permission-info')
    shown = [menu['path'] for menu in info['menus']]
    if sorted(shown) != sorted(top):
        problems.append(f'一级菜单应为 {top}，实际 {shown}')
    problems += [f'不该看到页面：{name} {page}' for name, page in pages(info['menus']) if page.startswith(tuple(hidden))]
    employee = one('SELECT id FROM hrm_employee WHERE user_id = %s AND deleted = 0', user_id(user))
    usable = SELF_SERVICE + (PORTAL if employee else []) + allowed
    for target in usable:
        code, message = call(user, target)
        if code != 0:
            problems.append(f'应该能用：{target} 返回 {code} {message}')
    for target in denied:
        code, message = call(user, target)
        if code != 403:
            problems.append(f'应该拒绝：{target} 返回 {code} {message}')
    print(f'{"通过" if not problems else "失败"}  {person(user)["name"]}（{"、".join(info["roles"])}）：'
          f'可用 {len(usable)} 个、拒绝 {len(denied)} 个{"" if employee else "；还没有员工档案，未检查员工端"}')
    for problem in problems:
        print('      ' + problem)
    return problems


def main():
    groups = ('pms_project_group', 'pms_knowledge_group')  # 第一次打开项目、知识库时，后端会给每个人建默认分组
    before = {table: one(f'SELECT COALESCE(MAX(id), 0) AS n FROM {table}')['n'] for table in groups}
    problems = []
    try:
        for case in CASES:
            problems += check(*case)
    finally:
        users = tuple(str(user_id(case[0])) for case in CASES)
        for table in groups:
            sql(f'DELETE FROM {table} WHERE id > %s AND creator IN %s', before[table], users)
        lib.finish()
    print(f'\n{len(CASES)} 个账号，{len(problems)} 个问题')
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
