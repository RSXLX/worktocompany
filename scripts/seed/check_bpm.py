"""流程自检：每个业务流程都用真实接口发起一张单据，按审批线通过，核对审批人和单据状态，最后全部删掉。

    python3 scripts/seed/check_bpm.py

不属于 run.py 的模块，改过流程、部门负责人或角色之后手工执行。环境变量见 lib.py。
不要和造数脚本同时执行：考勤和站内信没有记录来自哪张单据，是按执行期间新增的行清理的。
"""
import datetime as dt
import sys

import lib
from lib import api, one, person, rows, sql, user_id

made = []  # 本次创建的业务行：(表, 编号)，结束时倒序删除
started = []  # 本次发起的流程实例
files = []  # 本次上传的文件地址
failed = []


def create(user, path, table, data):
    """用业务接口新增一行，并记下来等着删除。"""
    number = api(user, 'POST', path, data)
    made.append((table, number))
    return number


def prove(name, table, number, expected, status='status', passed=2):
    """按审批线通过一张已提交的单据，核对审批人顺序和单据状态。"""
    process = one(f'SELECT process_instance_id AS id FROM {table} WHERE id = %s', number)['id']
    lib.check(process, f'{name}：提交后没有流程实例')
    started.append(process)
    passed_by = lib.approve(process)
    state = one(f'SELECT {status} AS state FROM {table} WHERE id = %s', number)['state']
    title = one('SELECT NAME_ AS name FROM ACT_HI_PROCINST WHERE ID_ = %s', process)['name']
    good = passed_by == expected and state == passed
    line = ' → '.join(person(username)['name'] for username in passed_by) or '自动通过'
    print(f'{"通过" if good else "失败"}  {name:<14}{title}：{line}，单据状态 {state}')
    if not good:
        failed.append(f'{name}：应为 {expected}、状态 {passed}，实际 {passed_by}、状态 {state}')


def soon(days, clock='09:00'):
    return lib.at(lib.next_workday(lib.today(), days), clock)


def leave_and_overtime():
    def leave(user, days):
        number = create(user, '/oa/leave-apply/create', 'oa_leave_apply', {
            'title': '自检请假', 'urgency': 1, 'type': 1, 'startTime': soon(1), 'reason': '自检',
            'endTime': soon(1) + dt.timedelta(days=days - 1, hours=9), 'fileUrls': []})
        api(user, 'POST', '/oa/leave-apply/submit', {'id': number})
        return number

    prove('请假 2 天', 'oa_leave_apply', leave('fangzhou', 2), ['shenzhixing'])
    prove('请假 5 天', 'oa_leave_apply', leave('fangzhou', 5), ['shenzhixing', 'chenyu'])
    prove('主管请假', 'oa_leave_apply', leave('shenzhixing', 1), ['chenyu'])
    prove('总经理请假', 'oa_leave_apply', leave('chenyu', 1), [])

    number = create('suqing', '/oa/overtime-apply/create', 'oa_overtime_apply', {
        'title': '自检加班', 'urgency': 1, 'type': 1, 'startTime': soon(1, '18:30'), 'endTime': soon(1, '21:00'),
        'reason': '自检'})
    api('suqing', 'POST', '/oa/overtime-apply/submit', {'id': number})
    prove('加班', 'oa_overtime_apply', number, ['luoxiaoman'])


def rejection():
    number = create('yejun', '/oa/leave-apply/create', 'oa_leave_apply', {
        'title': '自检驳回', 'urgency': 1, 'type': 2, 'startTime': soon(2), 'endTime': soon(2, '18:00'),
        'reason': '自检', 'fileUrls': []})
    api('yejun', 'POST', '/oa/leave-apply/submit', {'id': number})
    process = one('SELECT process_instance_id AS id FROM oa_leave_apply WHERE id = %s', number)['id']
    started.append(process)
    lib.reject(process, '自检驳回')
    state = one('SELECT status AS state FROM oa_leave_apply WHERE id = %s', number)['state']
    print(f'{"通过" if state == 3 else "失败"}  驳回后单据状态 {state}')
    if state != 3:
        failed.append(f'驳回：单据状态应为 3，实际 {state}')


def personnel():
    number = create('yejun', '/oa/regular-apply/create', 'oa_regular_apply', {
        'title': '自检转正', 'urgency': 1, 'startTime': lib.at(lib.day(-75), '09:00'), 'endTime': soon(10),
        'experience': '自检', 'understanding': '自检', 'growth': '自检', 'deficiency': '自检', 'improvement': '自检',
        'suggestion': '自检'})
    api('yejun', 'POST', '/oa/regular-apply/submit', {'id': number})
    prove('转正', 'oa_regular_apply', number, ['shenzhixing', 'songhe'])

    number = create('panyue', '/oa/resign-apply/create', 'oa_resign_apply', {
        'title': '自检离职', 'urgency': 1, 'handoverUserId': user_id('duheng'), 'unfinishedWork': '自检', 'reason': '自检',
        'hasPendingReimbursement': False})
    api('panyue', 'POST', '/oa/resign-apply/submit', {'id': number})
    prove('离职', 'oa_resign_apply', number, ['xutang', 'songhe', 'chenyu'])


def money():
    def reimburse(user, price):
        number = create(user, '/oa/reimbursement/create', 'oa_reimbursement', {
            'title': '自检报销', 'urgency': 1, 'witnessUserId': user_id('hesiyu'), 'customerName': '无', 'paymentMethod': 1,
            'reason': '自检', 'fileUrls': [], 'items': [{
                'expenseTime': lib.at(lib.day(-3), '12:00'), 'expenseType': 1, 'description': '自检', 'invoiceCount': 1,
                'price': price}]})
        api(user, 'POST', '/oa/reimbursement/submit', {'id': number})
        return number

    prove('报销 320 元', 'oa_reimbursement', reimburse('jiangwen', 320), ['zhouyining', 'tangke'])
    prove('报销 6800 元', 'oa_reimbursement', reimburse('jiangwen', 6800), ['zhouyining', 'tangke', 'chenyu'])
    prove('会计报销', 'oa_reimbursement', reimburse('yaolan', 90), ['tangke'])  # 主管就是财务负责人，只审一次


def travel():
    begin, end = lib.at(lib.day(-6), '09:00'), lib.at(lib.day(-4), '18:00')
    number = create('gaoyang', '/oa/travel-apply/create', 'oa_travel_apply', {
        'reason': '自检出差', 'startTime': begin, 'endTime': end, 'estimatedPrice': 1500, 'fileUrls': [], 'items': [{
            'departureAreaId': 310100, 'arrivalAreaId': 330100, 'startTime': begin, 'endTime': end, 'transportType': 2}]})
    api('gaoyang', 'POST', '/oa/travel-apply/submit', {'id': number})
    prove('出差 3 天', 'oa_travel_apply', number, ['luchuan'])

    ticket = lib.upload('gaoyang', '自检票据.txt', '自检')
    files.append(ticket)
    number = create('gaoyang', '/oa/travel-reimbursement/create', 'oa_travel_reimbursement', {
        'reason': '自检出差报销', 'startTime': begin, 'endTime': end, 'travelApplyId': number, 'fileUrls': [ticket], 'items': [{
            'expenseType': 1, 'expenseTime': begin, 'departureCity': '上海', 'arrivalCity': '杭州', 'price': 146}]})
    api('gaoyang', 'POST', '/oa/travel-reimbursement/submit', {'id': number})
    prove('出差报销', 'oa_travel_reimbursement', number, ['luchuan', 'tangke'])


def office():
    item = create('admin', '/oa/supply-item/create', 'oa_supply_item', {
        'deptId': person('admin')['dept_id'], 'name': '自检用品', 'category': 1, 'manageType': 1, 'unit': '个',
        'stockQuantity': 10, 'minStockQuantity': 1, 'status': 0, 'sort': 1})
    number = create('bailu', '/oa/supply-apply/create', 'oa_supply_apply', {
        'applyTime': soon(1), 'useType': 1, 'pickupMethod': 1, 'reason': '自检', 'items': [{'itemId': item, 'applyQuantity': 1}]})
    api('bailu', 'PUT', '/oa/supply-apply/submit', params={'id': number})
    prove('用品领用', 'oa_supply_apply', number, ['zhouyining', 'admin'])

    seal = create('admin', '/oa/seal/create', 'oa_seal', {
        'deptId': person('admin')['dept_id'], 'name': '自检印章', 'type': 6, 'keeperUserId': user_id('admin'),
        'keeperDeptId': person('admin')['dept_id'], 'status': 0, 'sort': 1})
    number = create('weiran', '/oa/seal-apply/create', 'oa_seal_apply', {
        'sealId': seal, 'reason': '自检', 'type': 3, 'mode': 1, 'documentTitle': '自检', 'documentCount': 1,
        'expectedUseTime': soon(1), 'urgent': False})
    api('weiran', 'PUT', '/oa/seal-apply/submit', params={'id': number})
    prove('用印', 'oa_seal_apply', number, ['luchuan', 'admin'])

    vehicle = create('admin', '/oa/vehicle/create', 'oa_vehicle', {
        'no': '自检 0001', 'name': '自检车辆', 'type': '轿车', 'seatCount': 5, 'barePrice': 100000, 'sort': 1, 'status': 0})
    now = dt.datetime.now().replace(microsecond=0)
    number = create('qinzhu', '/oa/vehicle-apply/create', 'oa_vehicle_apply', {
        'vehicleId': vehicle, 'startTime': now - dt.timedelta(hours=2), 'endTime': now + dt.timedelta(hours=1),
        'startLocation': '公司', 'endLocation': '公司', 'reason': '自检'})
    api('qinzhu', 'PUT', '/oa/vehicle-apply/submit', params={'id': number})
    prove('用车', 'oa_vehicle_apply', number, ['chengan', 'admin'])
    number = create('qinzhu', '/oa/vehicle-return/create', 'oa_vehicle_return', {
        'applyId': number, 'actualStartTime': now - dt.timedelta(hours=2), 'startLocation': '公司', 'reason': '自检',
        'actualReturnTime': now - dt.timedelta(minutes=5), 'returnLocation': '公司'})
    api('qinzhu', 'PUT', '/oa/vehicle-return/submit', params={'id': number})
    prove('还车', 'oa_vehicle_return', number, ['admin'])

    room = create('admin', '/oa/meeting-room/create', 'oa_meeting_room', {
        'name': '自检会议室', 'location': '自检', 'type': 1, 'managerUserId': user_id('admin'), 'status': 0, 'seatCount': 6,
        'equipments': [1], 'allowBooking': True, 'needApproval': True, 'bookingScope': 0, 'bookingUserIds': [], 'sort': 1,
        'fileUrls': []})
    number = create('hanfei', '/oa/meeting-room-booking/create', 'oa_meeting_room_booking', {
        'roomId': room, 'title': '自检会议', 'startTime': soon(1, '10:00'), 'endTime': soon(1, '11:00'),
        'moderatorUserId': user_id('hanfei'), 'attendeeUserIds': [user_id('linyichen')], 'reminderType': 1, 'fileUrls': []})
    api('hanfei', 'PUT', '/oa/meeting-room-booking/submit', params={'id': number})
    prove('会议室', 'oa_meeting_room_booking', number, ['admin'])


def documents():
    template = create('admin', '/oa/officialdoc-template/create', 'oa_official_doc_template', {
        'name': '自检模板', 'authorityName': '示例科技文件', 'fontSize': 48, 'separatorType': 0, 'status': 0, 'sort': 1})
    number = create('zhaoheng', '/oa/officialdoc-send/create', 'oa_official_doc_send', {
        'templateId': template, 'title': '自检发文', 'noPrefix': '示例自检', 'year': lib.today().year, 'sequence': 1,
        'secrecyLevel': 0, 'urgencyLevel': 0, 'disclosureType': 0, 'issueTime': soon(1),
        'sendDeptId': lib.dept_id('人事行政部'), 'mainDeptIds': [lib.dept_id('财务部')], 'copyDeptIds': [], 'content': '自检'})
    api('zhaoheng', 'POST', '/oa/officialdoc-send/submit', params={'id': number})
    prove('公文发文', 'oa_official_doc_send', number, ['songhe', 'admin', 'chenyu'])
    received = rows('SELECT id FROM oa_official_doc_receive WHERE send_id = %s', number)
    made.extend(('oa_official_doc_receive', row['id']) for row in received)
    lib.check(len(received) == 1, '公文发文通过后没有投递给主送部门')
    api('tangke', 'PUT', '/oa/officialdoc-receive/claim', params={'id': received[0]['id']})
    api('tangke', 'POST', '/oa/officialdoc-receive/submit', params={'id': received[0]['id']})
    prove('公文收文', 'oa_official_doc_receive', received[0]['id'], ['chenyu'])


def demo_leave():
    # 示例页面没有开放给普通员工，由林晓发起
    number = create('admin', '/bpm/oa/leave/create', 'bpm_oa_leave', {
        'type': 2, 'reason': '自检', 'startTime': soon(1), 'endTime': soon(1) + dt.timedelta(days=1)})
    prove('请假示例', 'bpm_oa_leave', number, ['songhe'])


def hrm_leave():
    employee = one('SELECT id FROM hrm_employee WHERE user_id = %s AND deleted = 0', user_id('mengqiu'))
    if not employee:  # HRM 数据还没造的时候，临时建一份档案
        create('songhe', '/hrm/employee/create', 'hrm_employee', {
            'name': '孟秋', 'jobNumber': '自检001', 'userId': user_id('mengqiu'), 'mobile': person('mengqiu')['mobile'],
            'deptId': person('mengqiu')['dept_id'], 'entryStatus': 1, 'status': 1, 'type': 1,
            'entryTime': lib.at(lib.day(-600), '09:00'), 'probation': 3})
    number = create('mengqiu', '/hrm/portal/attendance/leave/create', 'hrm_attendance_leave', {
        'type': '年假', 'startTime': soon(3), 'endTime': soon(3, '18:00'), 'day': 1, 'reason': '自检'})
    prove('考勤请假', 'hrm_attendance_leave', number, ['guomingyuan'], status='approval_status')


def crm():
    customer = create('gaoyang', '/crm/customer/create', 'crm_customer', {
        'name': '自检客户', 'ownerUserId': user_id('gaoyang')})
    contract = create('gaoyang', '/crm/contract/create', 'crm_contract', {
        'name': '自检合同', 'customerId': customer, 'ownerUserId': user_id('gaoyang'), 'orderDate': lib.at(lib.today(), '00:00'),
        'discountPercent': 0, 'totalPrice': 10000, 'products': []})
    api('gaoyang', 'PUT', '/crm/contract/submit', params={'id': contract})
    prove('合同审批', 'crm_contract', contract, ['luchuan', 'chenyu'], status='audit_status', passed=20)
    receivable = create('gaoyang', '/crm/receivable/create', 'crm_receivable', {
        'ownerUserId': user_id('gaoyang'), 'customerId': customer, 'contractId': contract, 'returnType': 4, 'price': 5000,
        'returnTime': lib.at(lib.today(), '00:00')})
    api('gaoyang', 'PUT', '/crm/receivable/submit', params={'id': receivable})
    prove('回款审批', 'crm_receivable', receivable, ['luchuan'], status='audit_status', passed=20)


def clean(before):
    """删掉本次造的单据和流程，以及它们带出来的考勤、数据权限、站内信和操作日志。"""
    lib.drop_process(*started)
    for table, number in reversed(made):
        if table == 'oa_supply_apply':
            sql('DELETE FROM oa_supply_apply_item WHERE apply_id = %s', number)
        if table == 'hrm_employee':
            sql('DELETE FROM hrm_employee_change_record WHERE employee_id = %s', number)
        kind = {'crm_customer': (2, 'CRM 客户'), 'crm_contract': (5, 'CRM 合同'), 'crm_receivable': (7, 'CRM 回款'),
                'hrm_employee': (0, 'HRM 员工档案')}.get(table)
        if kind:
            sql('DELETE FROM crm_permission WHERE biz_type = %s AND biz_id = %s', kind[0], number)
            sql('DELETE FROM system_operate_log WHERE id > %s AND type = %s AND biz_id = %s', before['log'], kind[1], number)
        sql(f'DELETE FROM {table} WHERE id = %s', number)
    for url in files:
        sql('''DELETE c FROM infra_file_content c JOIN infra_file f ON f.config_id = c.config_id AND f.path = c.path
               WHERE f.url = %s''', url)
        sql('DELETE FROM infra_file WHERE url = %s', url)
    # 请假、出差通过后会写一条考勤（类型 3 请假、4 出差），没有记录来自哪张单据
    users = tuple(user_id(name) for name in ('fangzhou', 'shenzhixing', 'chenyu', 'gaoyang'))
    sql('DELETE FROM oa_attendance WHERE id > %s AND type IN (3, 4) AND user_id IN %s', before['attendance'], users)
    sql("DELETE FROM system_notify_message WHERE id > %s AND template_code = 'hrm_employee_opened' AND user_id = %s",
        before['message'], user_id('mengqiu'))
    sql("DELETE FROM system_operate_log WHERE id > %s AND action LIKE '%%自检%%'", before['log'])


def main():
    lib.token('admin')
    tables = {'message': 'system_notify_message', 'log': 'system_operate_log', 'attendance': 'oa_attendance'}
    before = {name: one(f'SELECT COALESCE(MAX(id), 0) AS n FROM {table}')['n'] for name, table in tables.items()}
    try:
        for step in (leave_and_overtime, rejection, personnel, money, travel, office, documents, demo_leave, hrm_leave, crm):
            try:
                step()
            except Exception as error:  # 一类单据出错不影响检查其它的
                failed.append(f'{step.__name__}：{error}')
                print(f'失败  {step.__name__}：{error}')
    finally:
        clean(before)
        lib.finish()
    print(f'\n{len(started)} 张单据，{len(failed)} 个问题；自检数据已删除')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
