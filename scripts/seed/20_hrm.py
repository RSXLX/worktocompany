"""人力资源：员工档案、招聘、考勤、社保、薪资、绩效，以及三个工作台上的数字。

- 日常操作由宋禾（人事经理）和赵珩（行政专员）完成，请假、考核、工资条由员工自己操作，全部走接口；
  接口做不到的才写库：历史打卡、已经过去的时间、没有新增接口的字典型数据（职位类别、薪资项目录、默认考勤组）。
- 日期都从“今天”推算，每月 1 日、月底、周末执行也成立。
- 重跑会先清空租户 1 的全部 hrm_ 表再写，编号保持不变；对应的请假流程、站内信、操作日志、附件一并清掉。

内容在 data/hrm.py。
"""
import calendar
import datetime as dt
import importlib
import json
import random
import time

import lib
from lib import api, at, check, day, log, one, rows, sql

data = importlib.import_module('data.hrm')

HR, CLERK = 'songhe', 'zhaoheng'  # 人事经理、行政专员：人力资源模块的日常操作人
TODAY = lib.today()
_real = dt.datetime.now().replace(second=0, microsecond=0)
CLOCK = _real if TODAY == _real.date() else at(TODAY, '18:00')  # 现在；晚于它的打卡不写
# 工作上的事不晚于 NOW：晚上、清早、周末造数时，它是最近一次下班的时间
NOW = min(CLOCK, at(TODAY, '18:20')) if lib.is_workday(TODAY) and CLOCK.hour >= 9 else at(lib.next_workday(TODAY, -1), '18:20')
FOLDER = 'hrm'  # 附件在文件服务里的目录

people = {}  # 键（用户名；没有账号的用拼音）→ 档案要点，见 roster()
channels, post_types, posts, groups, months, templates, witnesses = ({} for _ in range(7))  # 名称 → 编号；考勤组；月度表；考核模板；证明人 → 电话
plans = []  # 绩效计划，收尾时给操作日志补时间
away = set()  # (用户名, 日期)：日常办公里已经通过的请假和出差，那几天不排面试和备忘


def run(ctx):
    clean()
    roster()
    settings()
    hire()
    resumes()
    recruit()
    insured()
    changes()
    attendance()
    leaves()
    clocks()
    insurance()
    performance()  # 季度奖金按考核系数算，排在工资前面
    salary()
    notes()
    polish()


# ========== 时间与小工具 ==========

def zero(date):
    """日期 → 当天零点，接口里的日期字段都是这个格式。"""
    return dt.datetime.combine(date, dt.time())


def past(date, clock):
    """过去的某个时刻；算出来比现在还晚时，退到几分钟前。"""
    return min(at(date, clock), NOW - dt.timedelta(minutes=3))


def month(offset=0):
    """往前或往后第几个月的第一天，0 是本月。"""
    count = TODAY.year * 12 + TODAY.month - 1 + offset
    return dt.date(count // 12, count % 12 + 1, 1)


def month_end(offset=0):
    return month(offset + 1) - dt.timedelta(days=1)


def plus_months(date, count):
    """加几个月；目标月份没有这一天时取月底，与后端 plusMonths 一致。"""
    count += date.year * 12 + date.month - 1
    year, index = count // 12, count % 12 + 1
    return dt.date(year, index, min(date.day, calendar.monthrange(year, index)[1]))


def workday(date):
    """不是工作日就顺延。"""
    return date if lib.is_workday(date) else lib.next_workday(date)


def onsite(date, step=1, key=HR):
    """那天请假或出差，就挪到 key 在公司的工作日；step 为 -1 时往前挪。"""
    while (key, date) in away:
        date = lib.next_workday(date, step)
    return date


def earlier(days):
    """本月内、大约 days 天前的工作日。月初没有那么多天，就取本月第一个工作日，最晚是今天。"""
    date = max(month(), day(-days))
    while date < TODAY and not lib.is_workday(date):
        date += dt.timedelta(days=1)
    return date


def ahead(days):
    """本月内、大约 days 天后的工作日。月底没有那么多天，就取本月最后一个工作日，最早是今天。"""
    date = min(month_end(), day(days))
    while date > TODAY and not lib.is_workday(date):
        date -= dt.timedelta(days=1)
    return date


def dice(*key):
    """按内容取随机数：同一个人同一天每次执行都一样。"""
    return random.Random('/'.join(map(str, key)))


def employee(key):
    """员工编号。"""
    return people[key]['id']


def sent(moment):
    """把刚才那次操作发出的站内信改到 moment。改过的先标成已读，用来和新发出的区分；最后哪些未读由 polish() 定。"""
    sql("UPDATE system_notify_message SET create_time = %s, read_status = 1 WHERE template_code LIKE 'hrm\\_%%' AND read_status = 0", moment)


def retime(table, moments):
    """一次改多条记录的时间：{编号: 时刻}。"""
    if moments:
        sql(';\n'.join(f'UPDATE {table} SET create_time = {lib.quote(moment)}, update_time = {lib.quote(moment)} WHERE id = {number}'
                       for number, moment in moments.items()))


def pdf(title, lines):
    """一页纸的 PDF。用阅读器自带的宋体显示，不嵌字体，不到 2 KB。"""
    def show(size, y, text):
        return f'BT /F1 {size} Tf 60 {y} Td <{text.encode("utf-16-be").hex()}> Tj ET'

    page = '\n'.join([show(18, 770, title)] + [show(11, 730 - 22 * i, line) for i, line in enumerate(lines)])
    objects = [
        '<< /Type /Catalog /Pages 2 0 R >>',
        '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
        '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>',
        f'<< /Length {len(page)} >>\nstream\n{page}\nendstream',
        '<< /Type /Font /Subtype /Type0 /BaseFont /STSong-Light /Encoding /UniGB-UCS2-H /DescendantFonts [6 0 R] >>',
        '<< /Type /Font /Subtype /CIDFontType0 /BaseFont /STSong-Light /DW 1000 /W [1 95 500] '
        '/CIDSystemInfo << /Registry (Adobe) /Ordering (GB1) /Supplement 2 >> /FontDescriptor 7 0 R >>',
        '<< /Type /FontDescriptor /FontName /STSong-Light /Flags 6 /FontBBox [-25 -254 1000 880] '
        '/ItalicAngle 0 /Ascent 880 /Descent -120 /CapHeight 880 /StemV 93 >>',
    ]
    text, offsets = '%PDF-1.4\n', []
    for number, body in enumerate(objects, 1):
        offsets.append(len(text))
        text += f'{number} 0 obj\n{body}\nendobj\n'
    table = ''.join(f'{offset:010d} 00000 n \n' for offset in offsets)
    return (f'{text}xref\n0 {len(objects) + 1}\n0000000000 65535 f \n{table}'
            f'trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{len(text)}\n%%EOF\n').encode()


# ========== 清理 ==========

def clean():
    """清掉上次写入的内容。编号从头开始，重跑后链接和关联编号不变。"""
    flows = rows('SELECT process_instance_id AS id FROM hrm_attendance_leave WHERE process_instance_id IS NOT NULL')
    lib.drop_process(*[flow['id'] for flow in flows])
    tables = [row['name'] for row in rows("""
        SELECT table_name AS name FROM information_schema.tables
        WHERE table_schema = %s AND table_name LIKE 'hrm\\_%%' ORDER BY table_name""", lib.DB['name'])]
    for table in tables:
        sql(f'DELETE FROM {table} WHERE tenant_id = {lib.TENANT_ID};\nALTER TABLE {table} AUTO_INCREMENT = 1')
    sql("DELETE FROM system_notify_message WHERE template_code LIKE 'hrm\\_%'")
    sql("DELETE FROM system_operate_log WHERE type LIKE 'HRM %'")
    sql(f"DELETE c FROM infra_file_content c JOIN infra_file f ON f.path = c.path WHERE f.path LIKE '{FOLDER}/%'")
    sql(f"DELETE FROM infra_file WHERE path LIKE '{FOLDER}/%'")
    log(f'清空 {len(tables)} 张表，撤掉 {len(flows)} 条请假流程')


# ========== 人员名单 ==========

def roster():
    """推算每个人的部门、上级、入职日期、状态和工号；这里只算，不写库。"""
    depts = {d['id']: d for d in rows(
        'SELECT id, name, parent_id, leader_user_id AS leader FROM system_dept WHERE tenant_id = 1 AND deleted = 0')}
    dept_ids = {d['name']: d['id'] for d in depts.values()}
    accounts = {u['username']: u for u in lib.people() if u['username'] in data.ARCHIVES}
    check(len(accounts) == 27, '演示账号不全，请先执行 run.py org')
    names = {u['id']: name for name, u in accounts.items()}
    people.clear()
    for name, user in accounts.items():
        dept = depts[user['dept_id']]
        while dept and names.get(dept['leader'], name) == name:  # 自己就是负责人时，上级在上一层
            dept = depts.get(dept['parent_id'])
        people[name] = dict(
            user_id=user['id'], name=user['name'], sex=user['sex'], mobile=user['mobile'], email=user['email'],
            dept_id=user['dept_id'], post=user['post'], level=None, leader=names[dept['leader']] if dept else None,
            status=1, entry=user['joined'], probation={'chenyu': 0, 'guomingyuan': 0}.get(name, 3))
    for key, (name, sex, tail, dept, post, level, leader, status, days) in data.STAFF.items():
        people[key] = dict(
            user_id=None, name=name, sex=sex, mobile=f'1990000{tail}', email=f'{key}@example.com',
            dept_id=dept_ids[dept], post=post, level=level, leader=leader, status=status,
            entry=workday(day(-days)), probation=3 if status in (1, 2) else 0)
    people['qiaoanning'].update(entry=almost_regular(2) or people['qiaoanning']['entry'], probation=2)
    for index, (name, sex, age, _, stage, *_, key) in enumerate(data.CANDIDATES):
        if stage not in (6, 8) or key in people:
            continue
        post, dept, leader, status, start = data.HIRES[key]
        entry = {'month': earlier(16), 'soon': ahead(3), 'next': workday(month(1)),
                 'later': workday(month(1) + dt.timedelta(days=13))}.get(start) or workday(day(-start))
        people[key] = dict(
            user_id=None, name=name, sex=sex, mobile=f'1990000{4001 + index}', email=f'{key}@example.com',
            dept_id=dept_ids[dept], post=post, level=None, leader=leader, status=status, entry=entry,
            probation=3 if status == 1 else 0, pending=stage == 6, age=age)
    for key, person in people.items():
        archive = data.ARCHIVES.get(key)
        person['level'] = archive and archive.get('level') or person['level']
        person['born'] = birthday(archive['born']) if archive else dt.date(TODAY.year - person['age'], 5, 20)
        person.setdefault('pending', False)
        person['leave'] = None
    for key, (days, *_) in data.QUITS.items():
        people[key]['leave'] = earlier(15) if days is None else workday(day(-days))
    people['dingyuhang']['last'] = max(ahead(31), day(1))  # 外包合同到期就走，本月底是最后一天
    away.clear()
    for table in ('oa_leave_apply', 'oa_travel_apply'):
        away.update((row['username'], date) for row in office(table) for date in row['dates'])
    joined = sorted((key for key in people if not people[key]['pending']), key=lambda key: people[key]['entry'])
    for number, key in enumerate(joined, 1):
        people[key]['job_number'] = f'SL{number:03d}'


def almost_regular(months):
    """试用期 months 个月、本月内还没到转正日的人，应该是哪天入职的；本月已经没有这样的日子时返回 None。"""
    for ahead_days in list(range(4, 32)) + [3, 2, 1]:
        entry = plus_months(day(ahead_days), -months)
        if day(ahead_days) <= month_end() and lib.is_workday(entry) and plus_months(entry, months) == day(ahead_days):
            return entry


def birthday(born):
    """固定日期直接用；('week', n) 落在本周第 n 天，('month', n) 落在本月、离今天约 n 天。"""
    if isinstance(born, str):
        return dt.date.fromisoformat(born)
    year, unit, offset = born
    date = lib.week()[offset] if unit == 'week' else day(offset) if day(offset) <= month_end() else day(-offset)
    return dt.date(year, date.month, min(date.day, 28) if date.month == 2 else date.day)


def id_number(person):
    """示例证件号：地区码 110000，顺序码 000 / 001，只有校验位是算出来的（接口会校验）。"""
    body = f'110000{person["born"]:%Y%m%d}00{1 if person["sex"] == data.MALE else 0}'
    return body + '10X98765432'[sum(int(n) * w for n, w in zip(body, (7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2))) % 11]


# ========== 基础设置 ==========

def settings():
    """字段显隐、招聘渠道、职位类别、淘汰原因。"""
    shown = ('country', 'nation', 'nativePlace', 'birthday', 'age', 'highestEducation', 'address', 'postLevel',
             'channelId', 'workAddress', 'workDetailAddress', 'companyAgeStartTime')
    for entry_status in (1, 2):
        api(HR, 'PUT', '/hrm/employee/config/create-field/save',
            {'entryStatus': entry_status, 'fields': [{'name': name, 'visible': True} for name in shown]})
    # 员工自己能改联系方式，姓名、证件、生日要找人事改
    editable = {'mobile': True, 'email': True, 'address': True, 'nation': True, 'nativePlace': True, 'highestEducation': True}
    api(HR, 'PUT', '/hrm/employee/config/archive-field/save', {'fields': [
        {'name': name, 'visible': True, 'editable': name in editable}
        for name in ('name', 'country', 'nation', 'idType', 'idNumber', 'sex', 'nativePlace', 'birthday', 'age',
                     'highestEducation', 'mobile', 'email', 'address')]})
    for sort, (name, remark, _) in enumerate(data.CHANNELS, 1):
        channels[name] = api(HR, 'POST', '/hrm/recruit/channel/create', {'name': name, 'sort': sort, 'remark': remark})
    since = at(people[HR]['entry'] + dt.timedelta(days=9), '14:20')
    lib.backdate('hrm_recruit_channel', channels.values(), since)
    api(HR, 'POST', '/hrm/recruit/config/eliminate-reason/save', {'reasons': data.ELIMINATE_REASONS})
    # 职位类别只有查询接口，没有新增入口
    for sort, (name, children) in enumerate(data.POST_TYPES, 1):
        parent = lib.insert('hrm_recruit_post_type', {
            'name': name, 'parent_id': 0, 'sort': sort, 'status': 0, 'create_time': since}, by=HR)[0]
        for number, child in zip(lib.insert('hrm_recruit_post_type', [
                {'name': child, 'parent_id': parent, 'sort': index, 'status': 0, 'create_time': since}
                for index, child in enumerate(children, 1)], by=HR), children):
            post_types[child] = number
    log(f'设置：招聘渠道 {len(channels)} 个，职位类别 {len(post_types)} 个')


# ========== 员工档案 ==========

def profile(key):
    """新增员工接口的请求体。"""
    person, archive = people[key], data.ARCHIVES.get(key, {})
    schools = archive.get('schools')
    body = {
        'name': person['name'], 'userId': person['user_id'], 'mobile': person['mobile'], 'email': person['email'],
        'sex': person['sex'], 'country': '中国', 'nation': archive.get('nation', '汉族'),
        'idType': 1, 'idNumber': id_number(person), 'birthday': zero(person['born']),
        'nativePlace': archive.get('native'), 'address': archive.get('address'),
        'highestEducation': schools[0][0] if schools else 8,
        'jobNumber': person.get('job_number'), 'entryStatus': 2 if person['pending'] else 1,
        'deptId': person['dept_id'], 'postName': person['post'], 'postLevel': person['level'],
        'leaderEmployeeId': person['leader'] and employee(person['leader']),
        'type': 1 if person['status'] in (1, 2) else 2, 'status': person['status'], 'probation': person['probation'],
        'entryTime': zero(person['entry']), 'companyAgeStartTime': zero(person['entry']),
        'workCity': data.CITY, 'workAddress': data.OFFICE, 'workDetailAddress': data.OFFICE_ADDRESS,
    }
    return {name: value for name, value in body.items() if value is not None}


def filed(key):
    """档案的建立时间：入职当天上午；人事经理到岗之前的老员工，由她到岗后补录。"""
    return past(max(people[key]['entry'], people[HR]['entry'] + dt.timedelta(days=3)), '09:40')


def hire():
    """建立员工档案，上级在前；由候选人转入的几位在 recruit() 里建。"""
    converted = {row[-1] for row in data.CANDIDATES if isinstance(row[-1], str)}
    waiting = [key for key in people if key not in converted]
    while waiting:
        ready = [key for key in waiting if not people[key]['leader'] or 'id' in people[people[key]['leader']]]
        check(ready, f'汇报关系有环：{waiting}')
        for key in ready:
            person = people[key]
            channel = {3: '校园招聘', 4: '行业社群', 5: '人才市场'}.get(person['status'])
            if person['probation']:  # 公司创始时就在的人、顾问、返聘、外包没有招聘渠道
                channel = '猎头合作' if person['level'] == 'M4' else dice('channel', key).choice(list(channels)[:3])
            person['id'] = api(HR, 'POST', '/hrm/employee/create', {
                **profile(key), 'channelId': channels.get(channel)})
            waiting.remove(key)
    log(f'员工档案：先建 {sum("id" in person for person in people.values())} 份')


def resumes():
    """教育、工作、培训经历，证书，紧急联系人，工资卡，合同。候选人转入的几位由 recruit() 再调用一次。"""
    for key, person in people.items():
        if 'id' not in person or person.get('resumed') or key not in data.ARCHIVES:
            continue
        person['resumed'] = True
        archive, owner, entry = data.ARCHIVES[key], {'employeeId': person['id']}, person['entry']
        for sort, (education, school, major, start, end) in enumerate(archive['schools'], 1):
            api(HR, 'POST', '/hrm/employee/education-experience/create', {
                **owner, 'education': education, 'graduateSchool': school, 'major': major, 'teachingMethods': 1,
                'admissionTime': zero(dt.date(start, 9, 1)), 'graduationTime': zero(dt.date(end, 6, 30)),
                'firstDegree': sort == len(archive['schools']), 'sort': sort})
        end = plus_months(entry, -1)
        for sort, (unit, post, months, reason, witness) in enumerate(archive['jobs'], 1):
            start = plus_months(end, -months)
            api(HR, 'POST', '/hrm/employee/work-experience/create', {
                **owner, 'workUnit': unit, 'postName': post, 'startTime': zero(start), 'endTime': zero(end),
                'reason': reason, 'witnessName': witness, 'witnessPhone': witness_phone(witness), 'sort': sort})
            end = plus_months(start, -1)
        for sort, (name, relation, unit, post) in enumerate(archive['contacts'], 1):
            api(HR, 'POST', '/hrm/employee/contact/create', {
                **owner, 'name': name, 'relation': relation, 'phone': f'1990000{3000 + person["id"] * 2 + sort}',
                'workUnit': unit, 'postName': post, 'address': archive['address'], 'sort': sort})
        for sort, (name, level, issuer, months) in enumerate(data.CERTIFICATES.get(key, ()), 1):
            issued = workday(plus_months(TODAY, -months))
            api(HR, 'POST', '/hrm/employee/certificate/create', {
                **owner, 'name': name, 'level': level, 'no': f'示例-{issued:%Y%m}-{person["id"]:03d}{sort}',
                'issuingAuthority': issuer, 'issuingTime': zero(issued), 'startTime': zero(issued), 'sort': sort})
        for sort, (course, organizer, months, duration, result) in enumerate(data.TRAININGS.get(key, ()), 1):
            start = workday(plus_months(TODAY, -months))
            api(HR, 'POST', '/hrm/employee/training-experience/create', {
                **owner, 'course': course, 'organizationName': organizer, 'startTime': zero(start),
                'endTime': zero(start), 'duration': duration, 'result': result, 'sort': sort})
        if person['status'] != 8:  # 外包人员的工资由用工单位发
            bank, branch = data.BANKS[person['id'] % len(data.BANKS)]
            api(HR, 'PUT', '/hrm/employee/salary-card/save', {
                **owner, 'bankCardNumber': f'62000000000000{person["id"]:05d}', 'bankAreaId': data.CITY_AREA,
                'bankName': bank, 'bankBranchName': branch})
        contracts(key)
        for kind, name in data.FILES.get(key, ()):
            attach(key, kind, name)


def witness_phone(name):
    """同一个证明人在不同员工的经历里，电话要一样。"""
    if name not in witnesses:
        witnesses[name] = f'1990000{5001 + len(witnesses)}'
    return witnesses[name]


def contracts(key):
    """劳动合同三年一签，到期续签；其他用工形式各有各的协议。"""
    person = people[key]
    kind, years = {3: (4, 0), 4: (5, 1), 5: (5, 1), 6: (9, 1), 7: (6, 1), 8: (7, 1)}.get(person['status'], (1, 3))
    start, number = person['entry'], 0
    while True:
        number += 1
        end = plus_months(start, 12 * years or 6) - dt.timedelta(days=1)
        if 'last' in person and end >= TODAY:
            end = person['last']
        if key in ('haojianguo', 'yanchong') and start <= TODAY <= end:  # 本月有两份协议到期
            end = month_end()
        left = person['leave'] and person['leave'] <= end
        last = left or end >= TODAY
        api(HR, 'POST', '/hrm/employee/contract/create', {
            'employeeId': person['id'], 'no': f'SL-HT-{start:%Y%m}-{person["id"]:03d}', 'type': kind,
            'startTime': zero(start), 'endTime': zero(end), 'term': years or 1, 'status': 2 if left or not last else 1,
            'signCompany': data.COMPANY, 'signTime': zero(start), 'expireRemind': True, 'sort': number,
            'remark': '因离职提前终止' if left else '到期后续签' if not last else '续签' if number > 1 else None})
        if last:
            return
        start = end + dt.timedelta(days=1)


def attach(key, kind, name):
    """给员工上传一份材料。"""
    person = people[key]
    lines = [f'姓名：{person["name"]}', f'工号：{person["job_number"]}', f'岗位：{person["post"]}',
             f'入职日期：{person["entry"]:%Y-%m-%d}', '', f'本页为演示用的{name}，不含真实个人信息。', '', data.COMPANY]
    url = lib.upload(HR, f'{name}-{person["name"]}.pdf', pdf(name, lines), FOLDER)
    api(HR, 'PUT', '/hrm/employee/file/save', {'employeeId': person['id'], 'type': kind, 'fileUrls': [url]})


# ========== 招聘 ==========

def recruit():
    """职位、候选人、面试；已经录用的候选人转成员工。"""
    kinds = {'success': '业务增长，补充人手', 'backend': '订单与库存项目扩充编制', 'pm_intern': '实习生计划', 'fe_intern': '实习生计划'}
    for key, (name, dept, kind, nature, count, years, education, low, high, owner, interviewers, urgent, days, _, text) \
            in data.POSTS.items():
        posts[key] = api(HR, 'POST', '/hrm/recruit/post/create', {
            'postName': name, 'deptId': lib.dept_id(dept), 'jobNature': nature, 'areaId': data.CITY_AREA,
            'recruitNum': count, 'reason': kinds.get(key, '年度编制内增补'), 'workTime': years, 'educationRequire': education,
            'minSalary': low, 'maxSalary': high, 'salaryUnit': 1, 'minAge': 20 if nature == 2 else 22,
            'maxAge': 28 if nature == 2 else 40, 'latestEntryTime': zero(workday(plus_months(day(-days), 4))),
            'ownerEmployeeId': employee(owner), 'interviewEmployeeIds': [employee(k) for k in interviewers],
            'description': text, 'emergencyLevel': urgent, 'postTypeId': post_types[kind]})
        lib.backdate('hrm_recruit_post', posts[key], past(onsite(workday(day(-days)), -1), '10:15'))
    coming = [date for date in (day(n) for n in range(0 if CLOCK.hour < 14 else 1, 16)) if lib.is_workday(date)]
    for index, row in enumerate(data.CANDIDATES):
        apply(index, row, coming)
    for key, row in data.POSTS.items():
        if row[13]:
            api(HR, 'PUT', '/hrm/recruit/post/update-status', {'id': posts[key], 'status': 0, 'stopReason': row[13]})
            sql('UPDATE hrm_recruit_post SET update_time = %s WHERE id = %s', past(onsite(workday(day(-row[12] // 2)), -1), '16:30'), posts[key])
    for name, _, enabled in data.CHANNELS:
        if not enabled:
            api(HR, 'PUT', '/hrm/recruit/channel/update-status', {'id': channels[name], 'status': 1})
            sql('UPDATE hrm_recruit_channel SET update_time = %s WHERE id = %s', at(workday(month(-9)), '11:30'), channels[name])
    resumes()
    stages = rows('SELECT status, COUNT(*) AS n FROM hrm_recruit_candidate GROUP BY status ORDER BY status')
    log(f'招聘：职位 {len(posts)} 个，候选人 {sum(s["n"] for s in stages)} 人，各阶段 {[s["n"] for s in stages]}')


def apply(index, row, coming):
    """一位候选人从投递到当前阶段。coming 是接下来的工作日，用来排还没进行的面试。"""
    name, sex, age, post, stage, channel, years, education, school, company, days, remark, extra = row
    applied = past(day(-days), f'{9 + index % 9:02d}:{index * 17 % 60:02d}')
    body = {'name': name, 'sex': sex, 'age': age, 'mobile': f'1990000{4001 + index}', 'postId': posts[post],
            'email': f'1990000{4001 + index}@example.com', 'workTime': years, 'education': education,
            'graduateSchool': school, 'latestWorkPlace': company, 'channelId': channels[channel], 'remark': remark}
    if stage in (3, 4, 5):
        lines = [f'姓名：{name}', f'年龄：{age}', f'工作年限：{years} 年', f'毕业院校：{school}',
                 f'最近工作单位：{company or "应届"}', f'应聘职位：{data.POSTS[post][0]}', '', '本页为演示用的简历，内容均为虚构。']
        body['resumeUrls'] = [lib.upload(HR, f'简历-{name}.pdf', pdf('个人简历', lines), FOLDER)]
    number = api(HR, 'POST', '/hrm/recruit/candidate/create', body)
    changed = applied

    def meet(turn, date, clock, result=None, comment=None):
        """安排一轮面试；result 是 2 通过、4 取消，不填就是还没有结果。返回这一步发生的时间。"""
        panel = data.POSTS[post][10][::-1 if turn == 1 else 1]  # 首轮由同组同事面，之后是负责人；不在公司就换一位
        lead = next((key for key in panel if (key, date) not in away), panel[0])
        meeting = api(HR, 'POST', '/hrm/recruit/interview/create', {
            'candidateId': number, 'type': 3 if turn == 1 and index % 3 else 1, 'interviewEmployeeId': employee(lead),
            'otherInterviewEmployeeIds': [employee(HR)] if turn > 1 and lead != HR and (HR, date) not in away else [], 'interviewTime': at(date, clock),
            'address': '线上会议，链接在邀请邮件里' if turn == 1 and index % 3 else f'{data.OFFICE}，前台登记',
            'remark': '请带作品集' if post == 'ux' else None})
        nearby = min(date, lib.next_workday(TODAY))  # 面试再远，也是这两天才约的
        arranged = max(min(lib.later(applied, 75), NOW - dt.timedelta(minutes=3)), past(onsite(lib.next_workday(nearby, -1 - index % 3), -1), f'{14 + index % 4}:{index * 13 % 60:02d}'))
        finished = max(arranged, past(date, clock) + dt.timedelta(minutes=70)) if result else arranged
        if result:
            api(HR, 'PUT', '/hrm/recruit/interview/update-result', {
                'id': meeting, 'result': result, 'cancelReason' if result == 4 else 'evaluate': comment})
        lib.backdate('hrm_recruit_interview', meeting, arranged, min(finished, NOW))
        sent(arranged)
        return min(finished, NOW)

    def move(status):
        api(HR, 'PUT', '/hrm/recruit/candidate/update-status', {'id': number, 'status': status})

    comments = data.INTERVIEW_COMMENTS[data.POSTS[post][2]]
    good = comments[index % len(comments):] + comments[:index % len(comments)]
    if stage == 2:
        move(2)
        changed = lib.later(applied, 240)
    elif stage == 3:
        turn = sum(other[4] == 3 for other in data.CANDIDATES[:index])
        date, clock = coming[turn % len(coming)], ('10:00', '14:00', '15:30', '11:00', '16:00', '14:30', '10:30')[turn % 7]
        second = name == '范承泽'
        if second:
            meet(1, lib.next_workday(TODAY, -5), '15:00', 2, good[0])
        changed = meet(2 if second else 1, date, clock)
        if name == '汤嘉言':
            meeting = one('SELECT id FROM hrm_recruit_interview WHERE candidate_id = %s', number)['id']
            api(HR, 'PUT', '/hrm/recruit/interview/update-result', {
                'id': meeting, 'result': 4, 'cancelReason': '候选人临时出差，下周另约时间'})
            changed = min(lib.later(changed, 420), NOW - dt.timedelta(minutes=10))
            sql('UPDATE hrm_recruit_interview SET update_time = %s WHERE id = %s', changed, meeting)
    elif stage == 4:
        back = sum(other[4] == 4 for other in data.CANDIDATES[:index]) + 1
        if back == 1:
            meet(1, onsite(lib.next_workday(TODAY, -8), -1), '10:30', 2, good[1])
        changed = meet(2 if back == 1 else 1, onsite(lib.next_workday(TODAY, -back), -1), ('14:00', '10:30', '15:00')[back - 1], 2, good[0])
    elif stage in (5, 6, 8):
        first = onsite(lib.next_workday(applied.date(), 3))
        meet(1, first, '14:00', 2, good[0])
        met = meet(2, onsite(lib.next_workday(first, 2)), '10:00', 2, good[1])
        move(5)
        changed = lib.later(met, 600)
        if stage != 5:
            changed = max(lib.later(met, 1500), NOW - dt.timedelta(days=200))
            people[extra]['id'] = api(HR, 'POST', '/hrm/recruit/candidate/convert-employee',
                                      {**profile(extra), 'candidateId': number})
            if stage == 8:
                changed = max(changed, past(people[extra]['entry'], '09:30'))
    elif stage == 7:
        reason, comment, turns = extra
        first = onsite(lib.next_workday(applied.date(), 3))
        changed = lib.later(applied, 700)
        if turns < 0:
            changed = meet(1, first, '14:00', 4, '候选人未到场，电话未接通')
        for turn in range(1, turns + 1):
            passed = turn < turns or turns == 2
            changed = meet(turn, onsite(lib.next_workday(first, 2)) if turn > 1 else first, '15:00', 2 if passed else None, good[turn - 1] if passed else None)
            changed = changed if passed else past(first, '16:20')
        if turns == 2:
            move(5)
            changed = lib.later(changed, 1400)
        api(HR, 'PUT', '/hrm/recruit/candidate/eliminate', {'id': number, 'eliminate': reason, 'remark': comment})
        if turns == 1:
            sql('UPDATE hrm_recruit_interview SET update_time = %s WHERE candidate_id = %s', changed, number)
    changed = max(applied, min(changed, NOW - dt.timedelta(minutes=2)))
    sql('UPDATE hrm_recruit_candidate SET create_time = %s, status_update_time = %s, update_time = %s WHERE id = %s',
        applied, changed, changed, number)


# ========== 参保资料 ==========

def insured():
    """社保方案，以及每个人用哪个方案。离职后不能再设置，所以排在异动之前。"""
    standard = (('养老保险', 1, 15, 8), ('医疗保险', 2, 9.5, 2), ('失业保险', 3, 0.5, 0.5), ('工伤保险', 4, 0.2, 0), ('住房公积金', 10, 12, 12))
    tiers = [('杭州社保 6000 档', 6000), ('杭州社保 10000 档', 10000), ('杭州社保 15000 档', 15000), ('杭州社保 22000 档', 22000)]
    schemes = {}
    for name, base in tiers + [('管理层（含补充公积金）', 22000)]:
        projects = [{'type': kind, 'name': title, 'baseAmount': base, 'corporateRate': company, 'personalRate': own}
                    for title, kind, company, own in standard]
        if name.startswith('管理层'):
            projects.append({'type': 11, 'name': '补充公积金', 'baseAmount': base, 'corporateRate': 5, 'personalRate': 5})
        schemes[name] = api(HR, 'POST', '/hrm/insurance/scheme/create', {
            'name': name, 'areaId': data.CITY_AREA, 'householdType': '不限户籍', 'type': 1, 'projectList': projects})
    schemes['最低缴费（固定金额）'] = api(HR, 'POST', '/hrm/insurance/scheme/create', {
        'name': '最低缴费（固定金额）', 'areaId': data.CITY_AREA, 'householdType': '不限户籍', 'type': 2, 'projectList': [
            {'type': kind, 'name': title, 'corporateAmount': round(4812 * company / 100, 2), 'personalAmount': round(4812 * own / 100, 2)}
            for title, kind, company, own in standard]})
    lib.backdate('hrm_insurance_scheme', schemes.values(), past(plus_months(month(-5), -1), '15:00'))
    count = 0
    for key, person in people.items():
        if person['status'] not in (1, 2) or person['pending']:
            continue  # 实习、兼职、劳务、外包不在公司参保
        pay = sum(data.SALARIES[key])
        scheme = ('管理层（含补充公积金）' if pay >= 30000 else '最低缴费（固定金额）' if pay < 8000 else
                  next(name for name, base in reversed(tiers) if pay >= base * 0.9 or base == 6000))
        api(HR, 'PUT', '/hrm/insurance/employee-info/save', {
            'employeeId': person['id'], 'firstSocialSecurity': person['born'].year >= 2000, 'firstAccumulationFund': person['born'].year >= 2000,
            'socialSecurityNumber': f'3301{person["id"]:08d}', 'accumulationFundNumber': f'0571{person["id"]:08d}',
            'socialSecurityStartMonth': zero(person['entry'].replace(day=1)), 'schemeId': schemes[scheme]})
        count += 1
    log(f'社保方案 {len(schemes)} 个，参保 {count} 人')


# ========== 异动 ==========

def changes():
    """转正、调岗、晋升、离职。本月的走接口，更早的补在异动记录里。"""
    history = []
    for key, person in people.items():
        past_ones = data.PAST_CHANGES.get(key, ())
        now = (person['dept_id'], person['post'], person['level'])
        spots = [(lib.dept_id(old[3]), old[4], old[5]) for old in past_ones] + [now]
        regular = plus_months(person['entry'], person['probation'])
        if person['status'] == 1 and not person['pending'] and person['probation'] \
                and regular < min(TODAY, person['leave'] or TODAY):
            history.append((key, 4, 3, spots[0], spots[0], regular, person['probation'], '试用期考核合格'))
        for index, (days, kind, reason, *_, remark) in enumerate(past_ones):
            history.append((key, kind, reason, spots[index], spots[index + 1], workday(day(-days)), None, remark))
    history.sort(key=lambda item: item[5])
    leader = lambda key: people[key]['leader'] and employee(people[key]['leader'])
    lib.insert('hrm_employee_change_record', [{
        'employee_id': employee(key), 'type': kind, 'reason': reason, 'old_dept_id': old[0], 'new_dept_id': new[0],
        'old_post_name': old[1], 'new_post_name': new[1], 'old_post_level': old[2], 'new_post_level': new[2],
        'old_work_address': data.OFFICE, 'new_work_address': data.OFFICE,
        'old_leader_employee_id': leader(key), 'new_leader_employee_id': leader(key), 'probation': probation,
        'effect_time': zero(date), 'applied_time': at(date, '09:30'), 'remark': remark, 'create_time': at(date, '09:30'),
    } for key, kind, reason, old, new, date, probation, remark in history], by=HR)

    # 乔安宁月底转正（还没到日子），戚晚晴从客服转到销售
    soon, moved = plus_months(people['qiaoanning']['entry'], 2), earlier(9)
    api(HR, 'POST', '/hrm/employee/regular', {
        'employeeId': employee('qiaoanning'), 'reason': 3, 'effectTime': zero(soon), 'remark': '试用期考核合格，按期转正'})
    api(HR, 'POST', '/hrm/employee/transfer', {
        'employeeId': employee('qiwanqing'), 'reason': 2, 'newDeptId': lib.dept_id('销售部'), 'newPostName': '销售助理',
        'newPostLevel': 'P3', 'newWorkAddress': data.OFFICE, 'newLeaderEmployeeId': employee('luchuan'),
        'effectTime': zero(moved), 'remark': '本人申请转岗，已和程安、陆川确认，客户交接完成'})
    people['qiwanqing'].update(dept_id=lib.dept_id('销售部'), post='销售助理', leader='luchuan')
    for key, date, applied in (('qiaoanning', lib.next_workday(TODAY, -1), False), ('qiwanqing', moved, True)):
        # 调岗接口生效后不写 applied_time，这里补上，否则定时任务以后会把它当成没处理过的再执行一次
        when = past(date, '10:10')
        sql('''UPDATE hrm_employee_change_record SET create_time = %s, update_time = %s, applied_time = %s
               WHERE employee_id = %s ORDER BY id DESC LIMIT 1''', when, when, when if applied else None, employee(key))

    leaving = [(key, people[key]['leave'], kind, reason, remark) for key, (_, kind, reason, remark) in data.QUITS.items()]
    leaving.append(('dingyuhang', people['dingyuhang']['last'], 1, 9, '外包合同到期不再续签，交接给罗小满'))
    for key, last, kind, reason, remark in leaving:
        asked = min(TODAY, workday(last - dt.timedelta(days=26)))
        api(HR, 'POST', '/hrm/employee/quit', {
            'employeeId': employee(key), 'planQuitTime': zero(last), 'applyQuitTime': zero(asked),
            'salarySettlementTime': zero(workday(plus_months(last, 1).replace(day=10))), 'type': kind, 'reason': reason, 'remark': remark})
        sql('UPDATE hrm_employee_quit_info SET create_time = %s, update_time = %s WHERE employee_id = %s',
            past(asked, '11:00'), past(min(last, TODAY), '17:30'), employee(key))
    log(f'异动：历史 {len(history)} 条，本月 2 条，离职 {len(leaving) - 1} 人，待离职 1 人')


# ========== 考勤 ==========

# 考勤组：名称、部门、指定员工、星期、上班、下班、午休、迟到扣款（2 按分钟 3 按次，元）、缺卡一次（元）
GROUPS = [
    ('总部标准工时', '示例科技', (), (1, 2, 3, 4, 5), '09:00', '18:00', '12:00', '13:00', (3, 20), 10),
    ('研发弹性班', '技术研发部', (), (1, 2, 3, 4, 5), '09:30', '18:30', '12:30', '13:30', (2, 1), 10),
    ('客户成功班', '客户成功部', (), (1, 2, 3, 4, 5), '08:30', '17:30', '12:00', '13:00', (3, 20), 10),
    ('后勤保障', None, ('qiaoanning', 'haojianguo', 'liaoguifen'), (1, 2, 3, 4, 5), '08:00', '17:00', '11:30', '12:30', (3, 10), 5),
    ('兼职与顾问', None, ('liuyiran', 'sunxiulan', 'yanchong'), (3,), '09:00', '18:00', '12:00', '13:00', (3, 0), 0),
]
OFFICE_POINT = {'longitude': 120.2106, 'latitude': 30.2084}
OFFICE_WIFI = {'ssid': 'SHILI-OFFICE', 'mac': '02:00:00:00:00:01'}


def attendance():
    """考勤组和节假日。"""
    settled = at(people[HR]['entry'] + dt.timedelta(days=20), '15:30')
    for name, dept, members, weeks, start, end, rest, back, late, missing in GROUPS:
        first, last = dt.time.fromisoformat(start), dt.time.fromisoformat(end)
        group = api(HR, 'POST', '/hrm/attendance/group/create', {
            'name': name, 'openWifiCard': True, 'openPointCard': True, 'rest': True, 'specialDates': [],
            'deptIds': [lib.dept_id(dept)] if dept else [], 'employeeIds': [employee(key) for key in members],
            'shifts': [{'weeks': list(weeks), 'startTime': start, 'endTime': end, 'restStartTime': rest, 'restEndTime': back,
                        'clockInStartTime': f'{first.hour - 2:02d}:00', 'clockInEndTime': '12:00',
                        'clockOutStartTime': '13:00', 'clockOutEndTime': '23:00', 'excludeRestTime': True}],
            'points': [{'name': data.OFFICE, 'address': data.OFFICE_ADDRESS, 'radius': 300, **OFFICE_POINT}],
            'wifis': [OFFICE_WIFI],
            'deductRule': {'lateMethod': late[0], 'lateDeductMoney': late[1], 'earlyMethod': late[0], 'earlyDeductMoney': late[1],
                           'absenteeismMethod': 1, 'absenteeismDeductMoney': 200, 'misscardMethod': 1, 'misscardDeductMoney': missing}})
        groups[name] = dict(id=group, dept=lib.dept_id(dept) if dept else None, members=set(members), weeks=set(weeks),
                            start=first, end=last)
        lib.backdate('hrm_attendance_group', group, settled)
    # 接口建不出默认考勤组，没有它时不属于任何部门的人会“未排班”
    sql('UPDATE hrm_attendance_group SET default_status = 1, update_time = create_time WHERE id = %s', groups['总部标准工时']['id'])
    days = [(dt.date(year, *date), 2) for year in (TODAY.year - 1, TODAY.year, TODAY.year + 1) for date in sorted(lib.FIXED_HOLIDAYS)]
    # 明年国庆后的第一个周六调休上班；只放在以后，历史打卡不用考虑它
    days.append((next(date for date in (dt.date(TODAY.year + 1, 10, 4 + index) for index in range(7)) if date.isoweekday() == 6), 1))
    for index, (date, kind) in enumerate(days):
        holiday = api(HR, 'POST', '/hrm/attendance/holiday/create', {'date': zero(date), 'type': kind})
        lib.backdate('hrm_attendance_holiday', holiday, past(workday(dt.date(date.year - 1, 11, 25)), f'16:{index:02d}'))
    log(f'考勤组 {len(groups)} 个，节假日 {len(days)} 天')


def shift(key, date):
    """某人某天的考勤组；休息日返回 None。规则与后端一致：先看指定员工，再看部门（逐级往上）。"""
    person = people[key]
    if not lib.is_workday(date) or date < person['entry'] or person['leave'] and date > person['leave'] or person['pending']:
        return None
    if 'group' not in person:
        dept, person['group'] = person['dept_id'], None
        person['group'] = next((group for group in groups.values() if key in group['members']), None)
        while not person['group']:
            person['group'] = next((group for group in groups.values() if group['dept'] == dept), None)
            dept = one('SELECT parent_id FROM system_dept WHERE id = %s', dept)['parent_id']
    return person['group'] if date.isoweekday() in person['group']['weeks'] else None


def office(table):
    """日常办公模块里已经通过的请假、出差。两个模块各存各的，同一次请假在考勤里也要登记，否则那几天会算成到岗。"""
    found = rows(f'''SELECT l.*, u.username FROM {table} l JOIN system_users u ON u.id = l.creator
                     WHERE l.status = 2 AND l.deleted = 0 AND l.tenant_id = {lib.TENANT_ID} AND l.start_time >= %s ORDER BY l.start_time, l.id''', zero(month(-2)))
    for row in found:
        row.update({field: dt.datetime.fromisoformat(row[field]) for field in ('start_time', 'end_time', 'create_time')})
        row['dates'] = [date for date in (row['start_time'].date() + dt.timedelta(days=n) for n in range((row['end_time'].date() - row['start_time'].date()).days + 1))
                        if lib.is_workday(date)]
    return [row for row in found if row['username'] in people and row['dates']]


def leaves():
    """请假：员工自己提交，主管、总经理在审批里处理，再把过去的单据改到当时。"""
    base = TODAY if lib.is_workday(TODAY) else lib.next_workday(TODAY, -1)
    entries = [(lib.next_workday(base, offset), user, kind, length, reason, result, opinion, None, None)
               for user, kind, offset, length, reason, result, opinion in data.LEAVES]
    agreed, busy = [], set()
    for row in office('oa_leave_apply'):
        kind = {1: '年假', 2: '事假', 3: '病假'}.get(row['type'], '调休')
        half = row['end_time'] - row['start_time'] < dt.timedelta(hours=6) and ('am0.5' if row['start_time'].hour < 12 else 'pm0.5')
        agreed.append((row['dates'][0], row['username'], kind, half or len(row['dates']), row['title'].split('：')[-1], 'pass', '同意，和请假单一致', row['create_time'],
                       '考勤里没有这个假期类型，按调休登记，不扣薪' if row['type'] > 3 else None))
        busy.update((row['username'], date) for date in row['dates'])

    def fits(entry):
        """自己准备的请假：和日常办公里的不重叠才用；那边最近造过数时，已通过的都以那边为准。"""
        date, user, _, length, _, result, *_ = entry
        dates = [n and lib.next_workday(date, n) or date for n in range(1 if isinstance(length, str) else length)]
        return (result != 'pass' or len(agreed) < 12) and not any((user, each) in busy for each in dates)

    entries = [entry for entry in entries if fits(entry)] + agreed
    entries.sort(key=lambda entry: entry[:2])
    counts = {}
    # 考勤的请假列表没有默认排序，按编号正序显示，所以从最近的开始建
    for index, (date, user, kind, length, reason, result, opinion, submitted, remark) in reversed(list(enumerate(entries))):
        group = shift(user, date)
        opens, closes = group['start'], group['end']
        half = isinstance(length, str) and length[:2]
        days = float(length[2:]) if half else length
        last = lib.next_workday(date, int(days) - 1) if days > 1 else date
        # 半天按四个工作小时算，上午那半天要跨过午休
        start = dt.datetime.combine(last, closes) - dt.timedelta(hours=4) if half == 'pm' else dt.datetime.combine(date, opens)
        end = dt.datetime.combine(date, opens) + dt.timedelta(hours=5) if half == 'am' else dt.datetime.combine(last, closes)
        number = api(user, 'POST', '/hrm/portal/attendance/leave/create', {
            'type': kind, 'startTime': start, 'endTime': end, 'day': days, 'reason': reason})
        flow = one('SELECT process_instance_id AS id FROM hrm_attendance_leave WHERE id = %s', number)['id']
        # 病假当天一早提交，其余提前两三天；还没批的都是这两天交的
        asked = past(date, '08:50') if kind == '病假' else at(lib.next_workday(min(date, base), -2 - index % 2), f'{10 + index % 6}:{index * 11 % 60:02d}')
        if result == 'wait':
            asked = at(lib.next_workday(base, -(index % 2)), f'{9 + index % 3:02d}:{index * 7 % 60:02d}')
        elif submitted:
            asked = submitted + dt.timedelta(minutes=4)
        asked = min(asked, NOW - dt.timedelta(minutes=40))
        steps, moment = [], asked
        if result == 'pass':
            passed = lib.approve(flow, opinion)
        elif result == 'reject':
            passed = [lib.reject(flow, opinion)]
        elif result == 'cancel':
            passed = [user]
            api(user, 'PUT', '/hrm/portal/attendance/leave/cancel', {'id': number, 'reason': opinion})
        else:
            passed = []
        for step in range(len(passed)):
            moment = min(lib.later(moment, 35 + (index * 37 + step * 61) % 190), NOW - dt.timedelta(minutes=3))
            steps.append(moment)
        lib.retime_process(flow, asked, *steps)
        lib.backdate('hrm_attendance_leave', number, asked, moment)
        if remark:
            sql('UPDATE hrm_attendance_leave SET remark = %s, update_time = update_time WHERE id = %s', remark, number)
        if steps:
            sql('UPDATE hrm_attendance_leave SET approval_time = %s, update_time = %s WHERE id = %s', moment, moment, number)
        if result == 'pass':
            people[user].setdefault('off', []).append((start, end))
        counts[result] = counts.get(result, 0) + 1
    log(f'请假 {len(entries)} 条：{counts}')


def clocks():
    """历史打卡：从两个月前的 1 日到现在，每人每个工作日两次。接口只能按当前时间打卡，所以直接写库。

    迟到、早退、缺卡按人和日期固定下来；请假覆盖到的时段不打卡；出差在外地打卡；晚于现在的不写。
    """
    records, forgotten = [], []
    areas, trips = {}, {}
    def walk(nodes):
        for node in nodes or ():
            areas[node['id']] = node['name']
            walk(node.get('children'))
    walk(api(HR, 'GET', '/system/area/tree'))
    for row in office('oa_travel_apply'):
        city = areas.get(json.loads(row['items'])[0]['arrivalAreaId'], '外地')
        trips.update({(row['username'], date): city for date in row['dates']})
    dates = [month(-2) + dt.timedelta(days=n) for n in range((TODAY - month(-2)).days + 1)]
    absent = ('dingyuhang', lib.next_workday(month(-1), 9))  # 有一天既没来也没请假
    for key, person in people.items():
        for date in dates:
            group = shift(key, date)
            if not group or (key, date) == absent:
                continue
            chance, city = dice('clock', key, date), trips.get((key, date))
            begin, finish = dt.datetime.combine(date, group['start']), dt.datetime.combine(date, group['end'])
            luck = chance.random()
            relaxed = person['status'] in (4, 6, 7) or key in ('songhe', 'zhouyining', 'admin') or city
            late = 0.07 if key == 'weiran' else 0.03
            arrive = begin - dt.timedelta(minutes=chance.randint(2, 28))
            leave = finish + dt.timedelta(minutes=int(chance.triangular(1, 130 if group['start'].minute else 75, 8)))
            if luck < late and not relaxed:
                arrive = begin + dt.timedelta(minutes=chance.choice((3, 5, 6, 9, 12, 16, 24)))
            elif luck > 0.99 and not relaxed:
                leave = finish - dt.timedelta(minutes=chance.choice((8, 15, 22, 35)))
            for kind, planned, actual in ((1, begin, arrive), (2, finish, leave)):
                if any(start <= planned <= end for start, end in person.get('off', ())) or actual > CLOCK:
                    continue
                if chance.random() < 0.006 and date < TODAY and not city:
                    forgotten.append((key, kind, planned))
                    continue
                wifi = chance.random() < 0.7 and not city
                records.append({
                    'employee_id': person['id'], 'type': kind, 'attendance_time': planned, 'clock_time': actual,
                    'source_type': 1, 'stage': 1, 'status': 1 if kind == 1 and actual > planned else 2 if kind == 2 and actual < planned else 0,
                    'address': f'{city}（出差）' if city else data.OFFICE_ADDRESS, **({'longitude': None, 'latitude': None} if city else OFFICE_POINT),
                    'remark': '出差' if city else None, 'ssid': OFFICE_WIFI['ssid'] if wifi else None,
                    'mac': OFFICE_WIFI['mac'] if wifi else None, 'create_time': actual, 'creator': str(person['user_id'] or people[CLERK]['user_id'])})
    records.sort(key=lambda record: record['clock_time'])
    for index in range(0, len(records), 1000):
        lib.insert('hrm_attendance_clock', records[index:index + 1000], by=CLERK)
    sql('UPDATE hrm_attendance_clock SET updater = creator, update_time = create_time')
    # 缺卡里有一部分由赵珩核实后补录
    fixed = forgotten[::2]
    for key, kind, planned in fixed:
        number = api(CLERK, 'POST', '/hrm/attendance/clock/create', {
            'employeeId': employee(key), 'type': kind, 'attendanceTime': planned, 'clockTime': planned + dt.timedelta(minutes=-6 if kind == 1 else 12),
            'address': data.OFFICE_ADDRESS, 'remark': '忘记打卡，已向主管核实'})
        lib.backdate('hrm_attendance_clock', number, past(lib.next_workday(planned.date()), '10:40'))
    log(f'打卡 {len(records) + len(fixed)} 条，其中补录 {len(fixed)} 条，缺卡 {len(forgotten) - len(fixed)} 次')


# ========== 月度社保 ==========

def insurance():
    """月度社保表：最近六个月，每月月初建表，建下一个月时上一个月自动归档。本月左思齐离职停保，姚岚调整基数。"""
    made, stopped = {}, []
    for offset in range(-5, 1):
        start = month(offset)
        record = api(HR, 'POST', '/hrm/insurance/month-record/create-first', {'year': start.year, 'month': start.month}) if offset == -5 \
            else api(HR, 'POST', '/hrm/insurance/month-record/create-next')
        made[offset] = record, past(workday(start.replace(day=3)), '10:20')
        sent(made[offset][1])
        # 15 日以后入职的从下个月开始交；接口会把当月入职的都算进来，要手工停掉
        fresh = tuple(person['id'] for person in people.values() if start + dt.timedelta(days=14) < person['entry'] < month(offset + 1)) or (0,)
        fresh = [row['id'] for row in rows('SELECT id FROM hrm_insurance_month_employee_record WHERE month_record_id = %s AND employee_id IN %s', record, fresh)]
        if fresh:
            api(HR, 'PUT', '/hrm/insurance/month-employee-record/stop-list', {'ids': fresh})
        stopped += fresh
    lines = {line['employee_id']: line for line in rows(
        'SELECT id, employee_id, scheme_id, projects FROM hrm_insurance_month_employee_record WHERE month_record_id = %s', made[0][0])}
    line = lines[employee('yaolan')]
    api(HR, 'PUT', '/hrm/insurance/month-employee-record/update', {'id': line['id'], 'schemeId': line['scheme_id'], 'projects': [
        {'schemeProjectId': project['schemeProjectId'], 'baseAmount': 11200} for project in json.loads(line['projects'])]})
    if employee('zuosiqi') in lines:
        api(HR, 'PUT', '/hrm/insurance/month-employee-record/stop-list', {'ids': [lines[employee('zuosiqi')]['id']]})
    changed = max(made[0][1], past(earlier(8), '16:05'))
    for offset, (record, moment) in made.items():
        lib.backdate('hrm_insurance_month_record', record, moment, made[offset + 1][1] if offset < 0 else changed)
        sql('UPDATE hrm_insurance_month_employee_record SET create_time = %s, update_time = %s WHERE month_record_id = %s', moment, moment, record)
    sql('UPDATE hrm_insurance_month_employee_record SET update_time = %s WHERE month_record_id = %s AND employee_id IN %s',
        changed, made[0][0], (employee('yaolan'), employee('zuosiqi')))
    log(f'月度社保表 {len(made)} 张，本月 {len(lines)} 人，历月停保 {len(stopped) + 1} 人次')


# ========== 绩效 ==========

FILL, TARGET, SELF, LEADER, AUDIT, CONFIRM, APPEAL, END = 1, 2, 3, 4, 5, 6, 7, 10  # 考核阶段
BY_LEADER = {'type': 1, 'level': 1}  # 直属上级


def review(name, rater, weight):
    return {'name': name, 'rater': rater, 'weight': weight, 'scoringType': 1, 'visibleContent': 2,
            'requiredSetting': True, 'rejectAuthority': rater['type'] != 4}


def during(base, offset, *key):
    """从 base 往后数 offset 个工作日，取上班时间里的一个时刻；不晚于现在。"""
    chance = dice('during', offset, *key)
    date = lib.next_workday(base, offset) if offset else base
    return past(date, f'{chance.choice((9, 10, 11, 14, 15, 16, 17)):02d}:{chance.randint(5, 55):02d}')


def turn_up(key, base, chance, first, last):
    """从 base 之后第 first 到 last 个工作日里挑一天，避开本人请假和出差的日子。"""
    picked = chance.randint(first, last)
    return next((n for n in [picked, *range(first, last + 1)] if (key, lib.next_workday(base, n)) not in away), picked)


class Plan:
    """一个考核计划。每一步都走真实接口，同时记下这一步该发生在什么时候，最后由 settle() 统一改时间。"""

    def __init__(self, name, cycle, keys, template, created, text, **config):
        self.name, self.created, self.moved, self.moments = name, created, created, {}
        self.keys = {person['id']: key for key, person in people.items()}
        self.steps = {key: [] for key in keys}  # 每人的考核单上依次发生的事，与动作记录一一对应
        self.reminders = {key: [] for key in keys}  # 其中会提醒下一个处理人的那几步
        plans.append(self)
        kind, value, number, start, end = cycle
        self.id = api(HR, 'POST', '/hrm/performance/plan/create', {
            'name': name, 'cycleType': kind, 'cycle': value, 'quarter': number, 'startTime': zero(start), 'endTime': zero(end),
            'description': text, 'scopes': [{'type': 1, 'employeeIds': [employee(key) for key in keys]}],
            'assessmentTemplateId': templates[template][0], 'assessmentConfig': templates[template][1],
            'resultTemplateId': templates['结果'][0], 'resultConfig': templates['结果'][1],
            'quotaSettingType': 1, 'targetConfirmation': False, 'reviewStages': [review('上级评分', BY_LEADER, 100)],
            'resultAudit': False, 'resultAuditStages': [], 'resultConfirmation': True,
            'appealStages': [{'type': 3, 'employeeId': employee(HR)}], 'appealTimeoutDays': 7, 'appealTimeoutAction': 1,
            'syncToSalary': False, **config})
        self.sheets = {self.keys[row['employee_id']]: row['id'] for row in rows(
            'SELECT id, employee_id FROM hrm_performance_assessment WHERE plan_id = %s', self.id)}
        check(set(self.sheets) == set(keys), f'{name}：参评人员不对')

    def operate(self, action, moment):
        """整个计划的操作：start 启动，open-scoring 开启评分，start-interview 发起面谈，archive 归档，terminate 终止。"""
        api(HR, 'POST', f'/hrm/performance/plan/{action}', params={'id': self.id})
        sent(moment)
        self.moved = self.moments[action] = moment
        ids = tuple(self.sheets.values())
        if action == 'start':
            self.stages = {(row['assessment_id'], row['type']): (row['id'], self.keys.get(row['handler_employee_id'])) for row in rows(
                'SELECT * FROM hrm_performance_assessment_stage WHERE assessment_id IN %s', ids)}
            self.quotas = {}
            for row in rows('SELECT * FROM hrm_performance_assessment_quota WHERE assessment_id IN %s ORDER BY id', ids):
                self.quotas.setdefault(row['assessment_id'], []).append(row)
        elif action == 'terminate':
            for steps in self.steps.values():
                steps.append(moment)

    def act(self, key, kind, path, moment, **body):
        """某个阶段的处理人做一件事。"""
        sheet = self.sheets[key]
        api(self.stages[sheet, kind][1], 'PUT', f'/hrm/portal/performance/assessment/{path}', {'assessmentId': sheet, **body})
        self.steps[key].append(moment)
        if path in ('fill-quota', 'reject-review-stage', 'submit-appeal') or body.get('pass') == 0 \
                or path == 'score' and (kind == SELF or (sheet, AUDIT) in self.stages):
            self.reminders[key].append(moment)

    def stage(self, key, kind):
        return self.stages[self.sheets[key], kind][0]

    def score(self, key, kind, moment, comment, level=None):
        """打分：各指标在这个人的平时水平上下浮动；按完成率算的指标填实际值，由后端算分。"""
        level = level or data.ABILITIES[key] + dice('level', self.name, key).randint(-3, 3) + (2 if kind == SELF else 0)
        quotas = []
        for quota in self.quotas[self.sheets[key]]:
            points = max(0, min(100, level + dice('points', self.name, key, kind, quota['name']).randint(-4, 4)))
            quotas.append({'id': quota['id'], 'actualValue': str(round(float(quota['target_value']) * points / 100, 1))}
                          if quota['score_type'] == 2 else {'id': quota['id'], 'finalScore': points})
        self.act(key, kind, 'score', moment, reviewStageId=self.stage(key, kind), comment=comment, quotas=quotas)

    def audit(self, key, moment, comment):
        self.act(key, AUDIT, 'handle-result-audit', moment, stageId=self.stage(key, AUDIT), comment=comment, **{'pass': 1})

    def confirm(self, key, moment, comment=None):
        self.act(key, CONFIRM, 'confirm-result', moment, comment=comment, **{'pass': 1})

    def settle(self):
        """把动作记录、待办提醒、阶段、考核单和计划的时间改回当时。"""
        ids, records, moments = tuple(self.sheets.values()), {}, {}
        for row in rows('SELECT id, assessment_id FROM hrm_performance_assessment_action_record WHERE assessment_id IN %s ORDER BY id', ids):
            records.setdefault(row['assessment_id'], []).append(row['id'])
        for key, sheet in self.sheets.items():
            done = records.get(sheet, [])
            check(len(done) == len(self.steps[key]), f'{self.name} {key}：动作记录 {len(done)} 条，实际做了 {len(self.steps[key])} 步')
            moments.update(zip(done, self.steps[key]))
        retime('hrm_performance_assessment_action_record', moments)
        moments, turns = {}, {sheet: iter(self.reminders[key]) for key, sheet in self.sheets.items()}
        for row in rows('''SELECT id, template_code AS code, template_params ->> '$.assessmentId' AS sheet FROM system_notify_message
                           WHERE template_code LIKE 'hrm\\_performance%' AND read_status = 0 ORDER BY id'''):
            # 退回时先提醒重做，再通知结果，两条是同一时刻
            moments[row['id']] = moment = next(turns[row['sheet']]) if row['code'] == 'hrm_performance_task_pending' else moment
        retime('system_notify_message', moments)
        sql("UPDATE system_notify_message SET read_status = 1 WHERE template_code LIKE 'hrm\\_performance%' AND read_status = 0")
        for table in ('dimension', 'quota', 'stage'):
            sql(f'UPDATE hrm_performance_assessment_{table} SET create_time = %s, update_time = %s WHERE assessment_id IN %s', self.created, self.created, ids)
        acted = '''SELECT MAX(create_time) FROM hrm_performance_assessment_action_record a WHERE a.%s'''
        sql(f'''UPDATE hrm_performance_assessment_stage s
                SET s.submit_time = COALESCE(({acted % 'stage_id = s.id'}), ({acted % 'assessment_id = s.assessment_id'})), s.update_time = s.submit_time
                WHERE s.assessment_id IN %s AND s.submit_time IS NOT NULL''', ids)
        # 被退回重写的阶段没有提交时间，它的分数取退回的时间
        scored = f'''COALESCE(s.submit_time, ({acted % 'assessment_id = s.assessment_id'}))'''
        sql(f'''UPDATE hrm_performance_assessment_quota_score q JOIN hrm_performance_assessment_stage s ON s.id = q.assessment_stage_id
                SET q.create_time = {scored}, q.update_time = {scored} WHERE s.assessment_id IN %s''', ids)
        sql(f'''UPDATE hrm_performance_assessment_appeal_record r SET r.create_time = ({acted % 'assessment_id = r.assessment_id'}), r.update_time = r.create_time
                WHERE r.assessment_id IN %s''', ids)
        submitted = 'SELECT MAX(submit_time) FROM hrm_performance_assessment_stage s WHERE s.assessment_id = x.id AND s.type'
        sql(f'''UPDATE hrm_performance_assessment x SET x.create_time = %s, x.update_time = GREATEST(%s, IFNULL(({acted % 'assessment_id = x.id'}), %s)),
                x.target_confirmation_time = IF(x.target_confirmation_time IS NULL, NULL, ({submitted} = 2)),
                x.result_audit_time = IF(x.result_audit_time IS NULL, NULL, IFNULL(({submitted} = 5), ({submitted} IN (3, 4)))),
                x.result_confirmation_time = IF(x.result_confirmation_time IS NULL, NULL, ({submitted} = 6)),
                x.appeal_submit_time = IF(x.appeal_submit_time IS NULL, NULL, ({acted % 'assessment_id = x.id'})),
                x.archive_time = IF(x.archive_time IS NULL, NULL, %s) WHERE x.id IN %s''', self.created, self.moved, self.created, self.moved, ids)
        sql('''UPDATE hrm_performance_assessment_stage s JOIN hrm_performance_assessment x ON x.id = s.assessment_id
               SET s.deadline_time = x.appeal_submit_time + INTERVAL 7 DAY, s.update_time = s.update_time WHERE x.id IN %s AND s.deadline_time IS NOT NULL''', ids)
        lib.backdate('hrm_performance_plan', self.id, self.created, self.moved)
        sql('UPDATE hrm_performance_plan SET terminate_time = %s, update_time = %s WHERE id = %s AND terminate_time IS NOT NULL', self.moved, self.moved, self.id)


def period(offset):
    """往前或往后第几个季度，0 是本季度：(类型, 年份, 第几季度, 开始, 结束)。"""
    start = month(offset * 3 - (TODAY.month - 1) % 3)
    return 2, str(start.year), (start.month - 1) // 3 + 1, start, plus_months(start, 3) - dt.timedelta(days=1)


def performance():
    """绩效：六套考核模板，十二个考核计划，从未开始到已归档都有。"""
    prepared = at(workday(month(-7)), '15:30')
    levels = [{'name': name, 'minScore': low, 'maxScore': high, 'coefficient': ratio} for name, low, high, ratio in data.RESULT_LEVELS]
    short = [{'name': name, 'minScore': low, 'maxScore': high, 'coefficient': ratio} for name, low, high, ratio in data.RESULT_LEVELS_SHORT]
    for name, items in (('五级结果', levels), ('三级结果', short)):
        number = api(HR, 'POST', '/hrm/performance/result-template/create', {'name': name, 'levels': items})
        templates.setdefault('结果', (number, {'name': name, 'levels': items}))
        lib.backdate('hrm_performance_result_template', number, prepared)
    for name, (text, dimensions) in data.ASSESSMENT_TEMPLATES.items():
        config = {'name': name, 'illustrate': text, 'scoreCalculation': 1, 'upperLimitType': 1, 'upperLimitScore': 100, 'dimensions': [
            {'name': title, 'quotaType': kind, 'weight': weight, 'remark': remark, 'allowEdit': free, 'quotas': [
                {'name': quota, 'illustrate': about, 'standard': standard, 'weight': share, 'scoreType': 2 if target else 1, 'targetValue': target}
                for quota, about, standard, share, target in quotas]} for title, kind, weight, remark, free, quotas in dimensions]}
        templates[name] = api(HR, 'POST', '/hrm/performance/assessment-template/create', config), config
        lib.backdate('hrm_performance_assessment_template', templates[name][0], prepared)

    self_first = [review('员工自评', {'type': 4}, 20), review('上级评分', BY_LEADER, 80)]
    boss = [{'type': 3, 'employeeId': employee('chenyu')}]
    hr = [{'type': 3, 'employeeId': employee(HR)}]
    numerals = '一二三四'
    # 陈屿没有上级，不参加考核；没有账号的人不能处理考核任务，也不列入
    staff = [key for key, person in people.items() if person['user_id'] and person['leader'] and not person['pending']]
    joined = lambda keys, start: [key for key in keys if people[key]['entry'] <= start + dt.timedelta(days=45)]
    general = lambda pool, key, turn: pool[(employee(key) + turn) % len(pool)]

    # 一、季度考核。本季度过了大半就考本季度，否则还在收上季度的尾
    latest = 0 if (TODAY - period(0)[3]).days >= 60 else -1
    for turn, offset in ((0, latest - 2), (1, latest - 1)):
        cycle = period(offset)
        base = workday(cycle[4] + dt.timedelta(days=1))
        plan = Plan(f'{cycle[1]} 年第{numerals[cycle[2] - 1]}季度绩效考核', cycle, joined(staff, cycle[3]), '综合考核（全员）',
                    during(base, -8, 'create', offset), '先自评，再由直属上级评分，总经理审核后逐一面谈。结果影响季度奖金。',
                    reviewStages=self_first, resultAudit=True, resultAuditStages=boss, syncToSalary=True, paidForMonth=f'{base:%Y-%m}')
        plan.operate('start', plan.created + dt.timedelta(minutes=25))
        plan.operate('open-scoring', at(base, '09:30'))
        for key in plan.sheets:
            plan.score(key, SELF, during(base, dice(offset, key).randint(1, 2), key, 'self'),
                       turn and data.SELF_COMMENTS.get(key) or general(data.GENERAL_SELF, key, turn))
            plan.score(key, LEADER, during(base, dice(offset, key).randint(3, 4), key, 'leader'),
                       turn and data.REVIEW_COMMENTS.get(key) or general(data.GENERAL_REVIEW, key, turn))
            plan.audit(key, during(base, 5, key, 'audit'), '同意')
        plan.operate('start-interview', at(lib.next_workday(base, 6), '09:20'))
        for key in plan.sheets:
            plan.confirm(key, during(base, turn_up(key, base, dice(offset, key), 7, 8), key, 'confirm'), '已面谈，对结果没有异议' if key in data.SELF_COMMENTS else None)
        plan.operate('archive', at(lib.next_workday(base, 9), '17:10'))
        plan.settle()

    # 秦竹转正前的考核，已归档
    regular = plus_months(people['qinzhu']['entry'], 3)
    done = lib.next_workday(regular, -6)
    plan = Plan('秦竹试用期考核', (6, '试用期', None, people['qinzhu']['entry'], regular - dt.timedelta(days=1)), ['qinzhu'], '市场销售岗位考核',
                during(done, -5, 'trial'), '转正前的考核，由程安评分。')
    plan.operate('start', plan.created + dt.timedelta(minutes=10))
    plan.operate('open-scoring', plan.created + dt.timedelta(minutes=12))
    plan.score('qinzhu', LEADER, during(done, -4, 'trial'), '三个月跟进了 14 家客户，工单首次响应明显变快，同意按期转正。', 88)
    plan.operate('start-interview', during(done, -3, 'trial'))
    plan.confirm('qinzhu', during(done, -2, 'trial'), '谢谢，会继续努力')
    plan.operate('archive', during(done, -1, 'trial'))
    plan.settle()

    # 正在进行的季度考核：有人还没自评，有人等上级评分，有人已经到总经理审核
    cycle = period(latest)
    base = lib.next_workday(TODAY, -4)
    plan = Plan(f'{cycle[1]} 年第{numerals[cycle[2] - 1]}季度绩效考核', cycle, joined(staff, cycle[3]), '综合考核（全员）',
                during(base, -3, 'create'), '先自评，再由直属上级评分，总经理审核后逐一面谈。结果影响季度奖金。',
                reviewStages=self_first, resultAudit=True, resultAuditStages=boss, syncToSalary=True, paidForMonth=f'{workday(cycle[4] + dt.timedelta(days=1)):%Y-%m}')
    plan.operate('start', plan.created + dt.timedelta(minutes=25))
    plan.operate('open-scoring', at(base, '09:30'))
    late = {'fangzhou', 'admin', 'weiran', 'hanfei', 'panyue', 'yaolan'}  # 还没自评
    scored = {'jiangwen', 'linyichen', 'gaoyang', 'songhe', 'tangke', 'luoxiaoman'}  # 上级已经评完
    for key in plan.sheets:
        if key in late:
            continue
        plan.score(key, SELF, during(base, dice('now', key).randint(1, 2), key, 'self'), general(data.GENERAL_SELF, key, 2))
        if key in scored:
            plan.score(key, LEADER, during(base, 3, key, 'leader'), general(data.GENERAL_REVIEW, key, 2))
        if key in ('linyichen', 'gaoyang'):
            plan.audit(key, during(base, 4, key, 'audit'), '同意')
    plan.act('duheng', LEADER, 'reject-review-stage', during(base, 3, 'duheng', 'reject'), reviewStageId=plan.stage('duheng', LEADER),
             reason='自评写得太笼统，请补充本季度三篇客户案例的阅读和线索数据')
    plan.settle()

    # 二、部门月度考核：上上个月的已归档，上个月的还在走
    def monthly(name, offset, keys, template, text, **config):
        start = month(offset)
        base = min(workday(month(offset + 1)), lib.next_workday(TODAY, -6))
        plan = Plan(f'{name} {start.year} 年 {start.month} 月绩效考核', (1, f'{start:%Y-%m}', None, start, month_end(offset)),
                    joined(keys, start), template, during(base, -3, name, 'create'), text, **config)
        plan.operate('start', plan.created + dt.timedelta(minutes=20))
        plan.operate('open-scoring', at(base, '09:40'))
        return plan, base

    develop = ['shenzhixing', 'luoxiaoman', 'linyichen', 'hanfei', 'mengqiu', 'fangzhou', 'yejun', 'suqing']
    market = ['duheng', 'panyue', 'gaoyang', 'weiran', 'qinzhu']
    for offset in (-2, -1):
        plan, base = monthly('技术研发部', offset, develop, '研发岗位考核', '各组组长对组员评分，结果由本人确认。对结果有异议，七天内可以申诉。')
        for key in plan.sheets:
            plan.score(key, LEADER, during(base, dice(offset, key).randint(1, 3), key, 'leader'), general(data.MONTH_COMMENTS['研发'], key, offset))
        plan.operate('start-interview', at(lib.next_workday(base, 4), '09:30'))
        for key in plan.sheets:
            if offset == -2 or key not in ('fangzhou', 'suqing', 'yejun'):
                plan.confirm(key, during(base, turn_up(key, base, dice(offset, key, 'confirm'), 4, 6), key, 'confirm'))
        if offset == -2:
            plan.operate('archive', at(lib.next_workday(base, 7), '16:40'))
        else:
            plan.act('suqing', CONFIRM, 'submit-appeal', past(lib.next_workday(TODAY, -2), '16:35'), reviewStageIds=[plan.stage('suqing', LEADER)],
                     appealReason='交付质量扣分依据的那条缺陷，原因是测试环境的数据被覆盖，不是漏测，缺陷单里有顾明远的说明。请核对后重新评定。')
        plan.settle()
    for offset in (-2, -1):
        plan, base = monthly('市场销售', offset, market, '市场销售岗位考核', '回款和新增客户按完成率计分，其余由上级打分，人事经理复核数据。',
                             resultAudit=True, resultAuditStages=hr, appealStages=boss)
        for key in plan.sheets:
            plan.score(key, LEADER, during(base, dice(offset, key).randint(1, 3), key, 'leader'), general(data.MONTH_COMMENTS['销售'], key, offset))
            if offset == -2 or key in ('duheng', 'gaoyang'):
                plan.audit(key, during(base, 4, key, 'audit'), '回款数据和财务核对一致')
        if offset == -2:
            plan.operate('start-interview', at(lib.next_workday(base, 5), '09:30'))
            for key in plan.sheets:
                plan.confirm(key, during(base, turn_up(key, base, dice(key), 5, 6), key, 'confirm'))
            plan.operate('archive', at(lib.next_workday(base, 7), '17:05'))
        plan.settle()
    plan, base = monthly('职能部门', -1, ['admin', 'zhaoheng', 'yaolan'], '职能岗位考核', '人事行政部、财务部试行月度考核。')
    plan.score('yaolan', LEADER, during(base, 1, 'yaolan'), '月结准时，两张往来单位对账单需要补盖章。')
    plan.operate('terminate', during(base, 3, 'terminate'))
    plan.settle()

    # 三、产品设计部的月度目标由员工自己填，周以宁确认。过了 20 号就开始定下个月的
    start = month(1 if TODAY.day >= 20 else 0)
    base = lib.next_workday(TODAY, -3)
    plan = Plan(f'产品设计部 {start.year} 年 {start.month} 月目标', (1, f'{start:%Y-%m}', None, start, plus_months(start, 1) - dt.timedelta(days=1)),
                ['zhouyining', 'jiangwen', 'hesiyu', 'bailu'], '月度目标考核（员工填写）', during(base, 0, 'goal'), '每人填 2～4 项目标，周以宁确认后执行，月底评分。',
                quotaSettingType=2, targetConfirmation=True, targetConfirmationStage=BY_LEADER)
    plan.operate('start', plan.created + dt.timedelta(minutes=15))
    for turn, (key, goals) in enumerate(data.GOALS.items()):
        preset = plan.quotas[plan.sheets[key]]
        free = next(quota['dimension_id'] for quota in preset if quota['name'] == '日常职责')
        plan.act(key, FILL, 'fill-quota', during(base, 1, key, 'fill'), quotas=[{'id': quota['id']} for quota in preset] + [
            {'dimensionId': free, 'name': name, 'description': about, 'standard': standard, 'weight': weight, 'scoreType': 1}
            for name, about, standard, weight in goals])
    plan.act('hesiyu', TARGET, 'confirm-target', during(base, 2, 'hesiyu', 'target'), comment='目标清楚，按这个执行', **{'pass': 1})
    plan.act('bailu', TARGET, 'confirm-target', during(base, 2, 'bailu', 'target'), comment='规范那一项请写明具体交付哪些组件', **{'pass': 0})
    plan.settle()

    # 四、还没开始评分的年度述职、还没启动的下季度考核
    heads = [key for key in ('zhouyining', 'guomingyuan', 'xutang', 'luchuan', 'chengan', 'songhe', 'tangke', 'shenzhixing', 'luoxiaoman')]
    base = lib.next_workday(TODAY, -15)
    plan = Plan(f'{TODAY.year} 年度管理者述职', (5, str(TODAY.year), None, dt.date(TODAY.year, 1, 1), dt.date(TODAY.year, 12, 31)), heads, '综合考核（全员）',
                during(base, 0, 'year'), '各部门负责人和组长参加，年底提交述职材料后开启评分。', reviewStages=self_first)
    plan.operate('start', during(base, 1, 'year'))
    plan.settle()
    cycle = period(latest + 1)
    plan = Plan(f'{cycle[1]} 年第{numerals[cycle[2] - 1]}季度绩效考核', cycle, joined(staff, cycle[3]), '综合考核（全员）', during(lib.next_workday(TODAY, -1), 0, 'next'),
                '沿用上季度的模板，季度末启动。', reviewStages=self_first, resultAudit=True, resultAuditStages=boss)
    plan.settle()
    log('绩效计划 {} 个，考核单 {} 张'.format(one('SELECT COUNT(*) AS n FROM hrm_performance_plan')['n'], one('SELECT COUNT(*) AS n FROM hrm_performance_assessment')['n']))


# ========== 薪资 ==========

BASE, POST, MERIT, MEAL, PHONE, TRAVEL = 10101, 10102, 30101, 20104, 20102, 20101  # 每月固定的工资项
BRACKETS = [(36000, 3, 0), (144000, 10, 2520), (300000, 20, 16920), (420000, 25, 31920), (660000, 30, 52920), (960000, 35, 85920), (None, 45, 181920)]


def raise_day(days):
    """调薪从异动的下个月 1 日起算。"""
    return plus_months(day(-days).replace(day=1), 1)


def pay(key, date, trial=False):
    """某一天的月薪构成 {薪资项: 金额}；date 之后才生效的调薪折回原来的水平，trial 为试用期（八五折）。"""
    person, (base, post, merit) = people[key], data.SALARIES[key]
    if person['status'] not in (1, 2):
        return {months['实习津贴' if person['status'] == 3 else '劳务费']: base}
    ratio = next((ratio for days, _, ratio, _ in data.RAISES.get(key, ()) if date < raise_day(days)), 1) * (0.85 if trial else 1)
    result = {BASE: base, POST: post, MERIT: merit}
    result = {code: round(value * ratio / 50) * 50 for code, value in result.items()}
    result[MEAL] = 400
    if person['level'].startswith('M') or person['dept_id'] == lib.dept_id('销售部'):
        result[PHONE] = 200
    if person['dept_id'] == lib.dept_id('销售部'):
        result[TRAVEL] = 300
    return result


def items(values):
    return [{'code': code, 'value': value} for code, value in values.items()]


def tax(amount):
    """累计应纳税所得额 → 累计应纳税额。"""
    rate, quick = next((rate, quick) for limit, rate, quick in BRACKETS if limit is None or amount <= limit)
    return round(max(0, amount * rate / 100 - quick), 2)


def salary_setup():
    """薪资项、计税规则、薪资组、调薪模板、工资条模板，以及每个人的定薪和历次调薪。"""
    ready = at(workday(month(-7)), '14:00')
    # 接口“同步薪资项”读的就是这张表；补上缺的再同步。
    # 考勤、社保、个税和合计由系统计算，标为系统项；其余分类企业可以停用，也可以往里加自己的薪资项
    present = {row['code'] for row in rows('SELECT code FROM hrm_salary_option_template')}
    lib.insert('hrm_salary_option_template', [dict(zip(
        ('code', 'parent_code', 'name', 'remark', 'type', 'tax_enabled', 'visible', 'calculate_enabled'), row),
        system_flag=(row[1] or row[0]) not in (10, 20, 30, 40, 50, 60, 130, 140, 150, 160, 170), create_time=ready)
        for row in data.OPTION_CATALOGUE if row[0] not in present], by='admin')
    api(HR, 'PUT', '/hrm/salary/option/sync')
    for name, parent, remark in (('劳务费', 10, '兼职、顾问、后勤人员按月结算'), ('实习津贴', 20, '实习生按月发放')):
        number = api(HR, 'POST', '/hrm/salary/option/create', {'parentCode': parent, 'name': name, 'remark': remark})
        months[name] = one('SELECT code FROM hrm_salary_option WHERE id = %s', number)['code']
    sql('UPDATE hrm_salary_option SET create_time = %s, update_time = %s', ready, ready)

    rules = {}
    for name, kind, enabled, threshold in (('工资薪金（累计预扣）', 1, True, 5000), ('劳务报酬', 2, True, 800), ('不计税', 3, False, 0)):
        rules[name] = api(HR, 'POST', '/hrm/salary/tax-rule/create', {
            'name': name, 'type': kind, 'taxEnabled': enabled, 'threshold': threshold, 'decimalScale': 2, 'cycleType': 2})
    dept = lambda *names: [lib.dept_id(name) for name in names]
    casual = [key for key, person in people.items() if key in data.SALARIES and person['status'] not in (1, 2)]
    numbers = [api(HR, 'POST', '/hrm/salary/group/create', {
        'name': name, 'taxRuleId': rules[rule], 'deptIds': depts, 'employeeIds': [employee(key) for key in members]})
        for name, rule, depts, members in (
            # 测试组按人指定：外包的丁宇航由供应商发薪，不进工资表
            ('产品研发', '工资薪金（累计预扣）', dept('产品设计部', '前端组', '后端组'), ['luoxiaoman', 'suqing']),
            ('市场与销售', '工资薪金（累计预扣）', dept('市场部', '销售部', '客户成功部'), []),
            ('职能与管理', '工资薪金（累计预扣）', dept('人事行政部', '财务部'), ['chenyu']),
            ('劳务与实习', '劳务报酬', [], casual))]
    lib.backdate('hrm_salary_tax_rule', rules.values(), ready)
    lib.backdate('hrm_salary_group', numbers, ready + dt.timedelta(minutes=20))
    numbers = [api(HR, 'POST', '/hrm/salary/change-template/create', {
        'name': name, 'defaultStatus': index == 0, 'options': [{'code': code, 'name': title} for code, title in options]})
        for index, (name, options) in enumerate((('年度调薪', ((BASE, '基本工资'), (POST, '岗位工资'))),
                                                 ('转正与晋升', ((BASE, '基本工资'), (POST, '岗位工资'), (MERIT, '绩效工资')))))]
    lib.backdate('hrm_salary_change_template', numbers, ready + dt.timedelta(minutes=35))

    # 工资条：应发、扣除、公司承担三段；系统默认模板接口建不出来，直接写库
    groups_ = [{'name': name, 'type': 1, 'code': code, 'sort': index, 'hidden': False} for index, (code, name) in enumerate(((-1, '合计'), (-2, '收入'), (-3, '扣除'), (-4, '公司承担')), 1)]
    def section(row):
        if row['code'] in (210101, 230101, 240101):
            return -1
        if row['parent_code'] in (110, 120):
            return -4
        if row['parent_code'] in (100, 200) or 10 <= row['parent_code'] <= 160 and row['type'] == 0:
            return -3
        return -2 if 10 <= row['parent_code'] <= 90 or row['parent_code'] in (130, 150, 170, 180) else None
    for index, row in enumerate(rows('SELECT code, parent_code, name, type FROM hrm_salary_option WHERE parent_code > 0 ORDER BY code')):
        if section(row):
            groups_.append({'name': row['name'], 'type': 2, 'code': row['code'], 'parentCode': section(row), 'sort': index + 1, 'hidden': False})
    months['工资条'] = groups_
    number = api(HR, 'POST', '/hrm/salary/slip-template/create', {'name': '标准工资条', 'hideEmpty': True, 'options': groups_})
    lib.backdate('hrm_salary_slip_template', number, ready + dt.timedelta(minutes=50))
    lib.insert('hrm_salary_slip_template', {'name': '系统默认模板', 'hide_empty': 1, 'default_status': 1, 'options': [], 'create_time': ready}, by='admin')

    # 定薪和历次调薪；试用期的标准一起定好
    count = 0
    for key in data.SALARIES:
        person = people[key]
        if person['pending']:
            continue
        full = person['status'] in (1, 2)
        records = [(person['entry'], 1, 0, '入职定薪' if full else '按协议约定')]
        records += [(raise_day(days), 2, reason, remark) for days, reason, _, remark in data.RAISES.get(key, ())]
        for date, kind, reason, remark in records:
            values = {code: value for code, value in pay(key, date).items() if key != 'qiwanqing' or code not in (PHONE, TRAVEL)}
            trial = {code: value for code, value in pay(key, date, True).items() if code in values} if full and kind == 1 else {}
            number = api(HR, 'PUT', '/hrm/salary/employee-info/update', {
                'employeeId': person['id'], 'recordType': kind, 'changeReason': reason, 'effectTime': zero(date), 'remark': remark,
                'salaryOptions': items(values), 'probationSalaryOptions': items(trial)})
            count += 1
    sql('''UPDATE hrm_salary_change_record SET create_time = GREATEST(effect_time - INTERVAL 53 HOUR,
               (SELECT entry_time + INTERVAL 630 MINUTE FROM hrm_employee e WHERE e.id = employee_id)), update_time = create_time''')
    sql('''UPDATE hrm_salary_employee_info i SET create_time = (SELECT MIN(create_time) FROM hrm_salary_change_record r WHERE r.employee_id = i.employee_id),
               update_time = (SELECT MAX(create_time) FROM hrm_salary_change_record r WHERE r.employee_id = i.employee_id)''')
    log(f'薪资项 {len(data.OPTION_CATALOGUE) + 2} 个，薪资组 4 个，定薪和调薪 {count} 条')


def salary():
    """工资表：两个月已归档并发了工资条，本月待核算。"""
    salary_setup()
    start = month(-2)
    api(HR, 'POST', '/hrm/salary/config/create', {'cycleStartDay': 1, 'socialSecurityMonthType': 1, 'startYear': start.year, 'startMonth': start.month})
    # 每月 10 日发上月工资，发完就归档并建下一张表
    payday = lambda offset: past(workday(month(offset + 1).replace(day=10)), '17:30')
    made = past(workday(month(-1)), '09:40')
    lib.backdate('hrm_salary_config', one('SELECT id FROM hrm_salary_config')['id'], made)
    keys, spans = {person['id']: key for key, person in people.items()}, {}
    for offset in (-2, -1, 0):
        start, last = month(offset), month_end(offset)
        number = one('SELECT id FROM hrm_salary_month_record WHERE year = %s AND month = %s', start.year, start.month)['id'] if offset == -2 \
            else api(HR, 'POST', '/hrm/salary/month-record/create-next')
        compute(number)
        lines = {keys[line['employee_id']]: line for line in rows(
            'SELECT id, employee_id, option_values FROM hrm_salary_month_employee_record WHERE month_record_id = %s', number)}
        ratios = api(HR, 'POST', '/hrm/salary/month-employee-record/performance-coefficients', {
            'year': start.year, 'month': start.month, 'employeeIds': [people[key]['id'] for key in lines]})
        away = {row['employee_id']: float(row['days']) for row in rows('''SELECT employee_id, SUM(day) AS days FROM hrm_attendance_leave
            WHERE type = '事假' AND approval_status = 2 AND start_time BETWEEN %s AND %s GROUP BY employee_id''', zero(start), at(last, '23:59'))}
        updates = []
        for key, line in lines.items():
            person = people[key]
            now = {value['code']: value['value'] for value in json.loads(line['option_values'])}
            extra = {50101: data.COMMISSIONS.get(key, (0, 0, 0))[offset + 2], 180101: data.OVERTIME.get(key, (0, 0, 0))[offset + 2]}
            if person['status'] in (1, 2):
                years = (last - person['entry']).days // 365
                extra[60101] = years * 100 if years >= 2 else 0
                extra[40102] = round(now.get(MERIT, 0) * float(ratios.get(str(person['id']), 0)), 2)
                # 事假按 21.75 天折算；同步考勤时假期扣款固定是 0，要人工填
                absent = round(away.get(person['id'], 0) * (now.get(BASE, 0) + now.get(POST, 0)) / 21.75, 2)
                extra.update({190104: absent, 200101: now.get(200101, 0) + absent})
                if person['leave'] and person['leave'] <= last:
                    # 离职当月：扣掉离职后的天数，未休的年假折成工资一起结清；合计不低于 5800，否则累计预扣会算出负的个税
                    fixed = sum(value for code, value in now.items() if 10000 <= code < 90000)
                    extra[140101] = round(fixed * (last - person['leave']).days / last.day, 2)
                    extra[130101] = round(max(fixed / 21.75 * 5, 5800 - fixed + extra[140101]), 2)
                # 专项附加扣除填本年累计；第一张表还要带上年初到上月的累计数
                first = max(dt.date(start.year, 1, 1), person['entry'].replace(day=1))
                count = (start.year - first.year) * 12 + start.month - first.month
                monthly = data.DEDUCTIONS.get(key, {})
                extra.update({260100 + kind: value * (count + 1) for kind, value in monthly.items()})
                if offset == -2 and count:
                    regular = plus_months(person['entry'], person['probation'])
                    income = sum(sum(pay(key, date, person['probation'] and date < regular).values()) for date in (plus_months(first, index) for index in range(count)))
                    income += count * sum(data.COMMISSIONS.get(key, (0,))) / 3
                    paid = count * (now.get(100101, 0) + now.get(100102, 0))
                    extra.update({250101: round(income, 2), 250102: 5000 * count, 250103: round(paid, 2),
                                  250105: tax(income - 5000 * count - paid - sum(monthly.values()) * count)})
            updates.append({'id': line['id'], 'optionValues': items({code: value for code, value in extra.items() if value or code in now})})
        api(HR, 'PUT', '/hrm/salary/month-employee-record/update-list', updates)
        paid = payday(offset)
        if offset < 0:
            groups_ = [[key for key in lines if people[key]['user_id'] and (offset == -2 or key != 'weiran')]] + ([['weiran']] if offset == -1 else [])
            for index, members in enumerate(groups_):
                batch = api(HR, 'POST', '/hrm/salary/slip-send-record/create', {
                    'monthRecordId': number, 'hideEmpty': True, 'options': months['工资条'], 'all': False, 'employeeIds': [people[key]['id'] for key in members]})
                moment = min(paid + dt.timedelta(hours=17 * index), NOW - dt.timedelta(minutes=2))
                lib.backdate('hrm_salary_slip_send_record', batch, moment)
                sent(moment)
                unread = [people[key]['id'] for key in ('fangzhou', 'admin', 'weiran', 'yejun', 'hanfei', 'panyue')] if offset == -1 else [0]
                # 多数人当晚就看了
                sql('''UPDATE hrm_salary_slip SET create_time = %s, update_time = IF(employee_id IN %s, %s, LEAST(%s + INTERVAL (id * 47 %% 290) MINUTE, %s)),
                       read_status = IF(employee_id IN %s, 0, 1) WHERE send_record_id = %s''', moment, tuple(unread), moment, moment, NOW, tuple(unread), batch)
            if offset == -1:
                slip = one('SELECT id FROM hrm_salary_slip WHERE employee_id = %s AND month_employee_record_id = %s', people['weiran']['id'], lines['weiran']['id'])
                api(HR, 'PUT', '/hrm/salary/slip/remark', {'id': slip['id'], 'remark': f'{start.month} 月有一笔回款日期更正，提成已按实际到账重算，次日补发本条。'})
                sql('UPDATE hrm_salary_slip SET update_time = create_time WHERE id = %s', slip['id'])
        touched = paid - dt.timedelta(hours=26) if offset < 0 else max(made, past(lib.next_workday(TODAY, -1), '17:20'))
        sql('UPDATE hrm_salary_month_employee_record SET create_time = %s, update_time = %s WHERE month_record_id = %s', touched, touched, number)
        spans[number] = made, min(paid + dt.timedelta(minutes=30), NOW) if offset < 0 else touched
        made = spans[number][1]
    # 本月的数据已经带出来预览，等宋禾确认后正式核算。工作台只统计“待核算”的工资表，所以保持这个状态
    sql('UPDATE hrm_salary_month_record SET status = 5 WHERE id = %s', number)
    for number, (created, archived) in spans.items():
        lib.backdate('hrm_salary_month_record', number, created, archived)

    # 下月生效的调薪：三个人待生效，一个人取消
    effective = month(1)
    result = api(HR, 'PUT', '/hrm/salary/employee-info/update-list', {
        'employeeIds': [employee(key) for key in ('duheng', 'mengqiu', 'hanfei', 'panyue')], 'type': 1, 'changeReason': 6, 'effectTime': zero(effective),
        'remark': '年度调薪', 'salaryOptions': [{'code': BASE, 'value': 6}, {'code': POST, 'value': 6}]})
    check(not result.get('failureEmployeeReasons'), f'批量调薪失败：{result}')
    waiting = {row['employee_id']: row['id'] for row in rows('SELECT id, employee_id FROM hrm_salary_change_record WHERE status = 0')}
    api(HR, 'PUT', '/hrm/salary/change-record/cancel', params={'id': waiting[employee('panyue')]})
    asked = past(lib.next_workday(TODAY, -3), '15:10')
    lib.backdate('hrm_salary_change_record', waiting.values(), asked)
    sql('UPDATE hrm_salary_change_record SET remark = %s, update_time = %s WHERE id = %s', '年度调薪，入职不满一年，改到年中一起调', past(lib.next_workday(TODAY, -2), '11:20'), waiting[employee('panyue')])
    log('工资表 3 张，工资条 {} 份'.format(one('SELECT COUNT(*) AS n FROM hrm_salary_slip')['n']))


def compute(number):
    """核算工资表，社保和考勤从系统同步。这个接口只收 multipart 表单。"""
    mark = 'hrm-seed-form'
    reply = lib._send('POST', f'/hrm/salary/month-record/compute-import?id={number}&syncInsuranceData=true&syncAttendanceData=true', {
        'Content-Type': f'multipart/form-data; boundary={mark}', 'tenant-id': str(lib.TENANT_ID), 'Authorization': 'Bearer ' + lib.token(HR)},
        f'--{mark}\r\nContent-Disposition: form-data; name="id"\r\n\r\n{number}\r\n--{mark}--\r\n'.encode())
    if reply.get('code') != 0:
        raise lib.ApiError(HR, 'POST', '/hrm/salary/month-record/compute-import', reply.get('code'), reply.get('msg'))


# ========== 备忘 ==========

def notes():
    """工作台日历里的个人备忘，各人自己记。每周第一个工作日那一条是例会，前三周到下两周都有。"""
    sunday, count = lib.week()[0] - dt.timedelta(days=1), 0
    for user, items_ in data.NOTES.items():
        for nth, clock, text in items_:
            for week in range(-3, 3) if nth == 0 else (0,):
                date = lib.next_workday(sunday + dt.timedelta(weeks=week), nth + 1)
                if (user, date) in away:
                    continue
                api(user, 'POST', '/hrm/employee/personal-note/create', {'content': text, 'reminderTime': at(date, clock)})
                count += 1
    sql('UPDATE hrm_employee_personal_note SET create_time = LEAST(reminder_time - INTERVAL 7 DAY, %s), update_time = create_time', NOW - dt.timedelta(minutes=25))
    log(f'备忘 {count} 条')


# ========== 收尾 ==========

INTERVIEWS = '(SELECT id, candidate_id, create_time, update_time FROM hrm_recruit_interview WHERE result = {}) x'
# 操作日志的时间从业务表取：(类型, 子类型, 表, 对应 biz_id 的列, 时间列)。同一对象的第几条日志，对应表里的第几条记录
LOG_SOURCES = [
    ('HRM 员工档案', '创建员工档案', 'hrm_employee', 'id', 'create_time'),
    ('HRM 员工档案', '新增员工教育经历', 'hrm_employee_education_experience', 'employee_id', 'create_time'),
    ('HRM 员工档案', '新增员工工作经历', 'hrm_employee_work_experience', 'employee_id', 'create_time'),
    ('HRM 员工档案', '新增员工联系人', 'hrm_employee_contact', 'employee_id', 'create_time'),
    ('HRM 员工档案', '新增员工证书', 'hrm_employee_certificate', 'employee_id', 'create_time'),
    ('HRM 员工档案', '新增员工培训经历', 'hrm_employee_training_experience', 'employee_id', 'create_time'),
    ('HRM 员工档案', '新增员工合同', 'hrm_employee_contract', 'employee_id', 'create_time'),
    ('HRM 员工档案', '保存员工工资卡', 'hrm_employee_salary_card', 'employee_id', 'create_time'),
    ('HRM 员工档案', '更新员工材料附件', 'hrm_employee_file', 'employee_id', 'create_time'),
    ('HRM 员工档案', '办理员工%', '(SELECT MAX(id) AS id, employee_id, MAX(create_time) AS create_time FROM hrm_employee_change_record GROUP BY employee_id) x', 'employee_id', 'create_time'),
    ('HRM 员工档案', '设置员工离职', 'hrm_employee_quit_info', 'employee_id', 'create_time'),
    ('HRM 员工参保信息', '保存员工参保信息', 'hrm_insurance_employee_info', 'employee_id', 'create_time'),
    ('HRM 招聘渠道', '创建招聘渠道', 'hrm_recruit_channel', 'id', 'create_time'),
    ('HRM 招聘渠道', '更新招聘渠道状态', 'hrm_recruit_channel', 'id', 'update_time'),
    ('HRM 招聘职位', '创建招聘职位', 'hrm_recruit_post', 'id', 'create_time'),
    ('HRM 招聘职位', '更新招聘职位状态', 'hrm_recruit_post', 'id', 'update_time'),
    ('HRM 招聘候选人', '创建招聘候选人', 'hrm_recruit_candidate', 'id', 'create_time'),
    ('HRM 招聘候选人', '安排招聘面试', 'hrm_recruit_interview', 'candidate_id', 'create_time'),
    ('HRM 招聘候选人', '面试通过', INTERVIEWS.format(2), 'candidate_id', 'update_time'),
    ('HRM 招聘候选人', '取消面试', INTERVIEWS.format(4), 'candidate_id', 'update_time'),
    # 录用的人先改成“沟通 offer”再转员工，前一步算在最后一轮面试的次日
    ('HRM 招聘候选人', '更新招聘候选人状态', '''(SELECT id, IF(status IN (2, 5), status_update_time, LEAST(status_update_time, (SELECT MAX(i.update_time) + INTERVAL 1 DAY
        FROM hrm_recruit_interview i WHERE i.candidate_id = c.id))) AS moment FROM hrm_recruit_candidate c) x''', 'id', 'moment'),
    ('HRM 招聘候选人', '淘汰招聘候选人', 'hrm_recruit_candidate', 'id', 'status_update_time'),
    ('HRM 招聘候选人', '招聘候选人转员工', 'hrm_recruit_candidate', 'id', 'status_update_time'),
    ('HRM 考勤组', '创建考勤组', 'hrm_attendance_group', 'id', 'create_time'),
    ('HRM 社保方案', '创建社保方案', 'hrm_insurance_scheme', 'id', 'create_time'),
    ('HRM 月度社保表', '创建月度社保表', 'hrm_insurance_month_record', 'id', 'create_time'),
    ('HRM 月度社保表', '批量停止员工参保', 'hrm_insurance_month_record', 'id', 'update_time'),
    ('HRM 月度社保表', '调整员工月度参保方案', 'hrm_insurance_month_record', 'id', 'update_time'),
    ('HRM 薪资项', '创建薪资项', 'hrm_salary_option', 'id', 'create_time'),
    ('HRM 薪资计税规则', '创建薪资计税规则', 'hrm_salary_tax_rule', 'id', 'create_time'),
    ('HRM 薪资组', '创建薪资组', 'hrm_salary_group', 'id', 'create_time'),
    ('HRM 员工薪资', '员工定薪调薪', 'hrm_salary_change_record', 'employee_id', 'create_time'),
    ('HRM 员工薪资', '批量调薪', '(SELECT 1 AS id, employee_id, MAX(create_time) AS create_time FROM hrm_salary_change_record GROUP BY employee_id) x', 'employee_id', 'create_time'),
    ('HRM 月度工资表', '创建月度工资表', 'hrm_salary_month_record', 'id', 'create_time'),
    ('HRM 月度工资表', '核算月度工资表', '(SELECT 1 AS id, month_record_id, MIN(create_time) - INTERVAL 35 MINUTE AS moment FROM hrm_salary_month_employee_record GROUP BY month_record_id) x', 'month_record_id', 'moment'),
    ('HRM 月度工资表', '在线修改员工月度工资', '(SELECT 1 AS id, month_record_id, MIN(create_time) AS moment FROM hrm_salary_month_employee_record GROUP BY month_record_id) x', 'month_record_id', 'moment'),
    ('HRM 工资条', '发放工资条', 'hrm_salary_slip_send_record', 'id', 'create_time'),
    ('HRM 绩效考核', '%', 'hrm_performance_assessment_action_record', 'assessment_id', 'create_time'),
]
PLAN_LOGS = {'start': '启动绩效计划', 'open-scoring': '开启绩效评分', 'start-interview': '发起绩效面谈', 'archive': '归档绩效计划', 'terminate': '终止绩效计划'}


def polish():
    """收尾：接口写下的档案、站内信、操作日志都带着脚本运行的时间，按业务发生的先后改回去。"""
    since = at(people[HR]['entry'] + dt.timedelta(days=9), '14:20')
    # 档案：入职当天上午建立，更早入职的由宋禾到岗后补录；待入职的，在候选人转员工时建立
    sql('''UPDATE hrm_employee e LEFT JOIN hrm_recruit_candidate c ON c.id = e.candidate_id AND e.entry_status = 2
           SET e.create_time = COALESCE(c.status_update_time, LEAST(%s, GREATEST(%s, e.entry_time + INTERVAL 580 MINUTE)))''', NOW, filed('chenyu'))
    sql('''UPDATE hrm_employee e SET e.update_time = GREATEST(e.create_time,
           IFNULL((SELECT MAX(create_time) FROM hrm_employee_change_record r WHERE r.employee_id = e.id AND r.applied_time IS NOT NULL), e.create_time),
           IFNULL((SELECT MAX(create_time) FROM hrm_employee_quit_info q WHERE q.employee_id = e.id), e.create_time))''')
    # 学历、合同等随档案录入；入职以后才有的证书、培训、续签合同，按各自的日期
    for minute, (table, begins) in enumerate((
            ('employee_education_experience', None), ('employee_work_experience', None), ('employee_contact', None), ('employee_certificate', 'issuing_time'),
            ('employee_training_experience', 'start_time'), ('employee_contract', 'start_time'), ('employee_salary_card', None), ('employee_file', None),
            ('insurance_employee_info', None)), 1):
        moment = f'e.create_time + INTERVAL {minute * 6} MINUTE'
        if begins:
            moment = f'GREATEST({moment}, t.{begins} + INTERVAL 16 HOUR)'
        sql(f'''UPDATE hrm_{table} t JOIN hrm_employee e ON e.id = t.employee_id
                SET t.create_time = LEAST(%s, {moment}), t.update_time = LEAST(%s, {moment})''', NOW, NOW)
    sql('UPDATE infra_file f JOIN hrm_employee_file t ON t.url = f.url SET f.create_time = t.create_time, f.update_time = t.create_time')
    sql("UPDATE infra_file f JOIN hrm_recruit_candidate c ON INSTR(c.resume_urls, f.url) SET f.create_time = c.create_time, f.update_time = c.create_time")
    sql('UPDATE hrm_config SET create_time = %s, update_time = %s', since, since)
    sql('UPDATE hrm_insurance_scheme_project p JOIN hrm_insurance_scheme s ON s.id = p.scheme_id SET p.create_time = s.create_time, p.update_time = s.create_time')

    # 站内信：员工端开通通知跟着档案走。过去的都看过了，还没办的考核、没看的工资条、刚约的面试留着未读
    sql('''UPDATE system_notify_message m JOIN hrm_employee e ON e.user_id = m.user_id
           SET m.create_time = e.create_time, m.update_time = e.create_time WHERE m.template_code = 'hrm_employee_opened' ''')
    sql("UPDATE system_notify_message SET read_status = 1, read_time = LEAST(create_time + INTERVAL (15 + id * 37 %% 300) MINUTE, %s) WHERE template_code LIKE 'hrm\\_%%'", NOW)
    recent = at(lib.next_workday(TODAY, -5), '00:00')
    unread = [row['id'] for row in rows('''
        SELECT m.id FROM system_notify_message m JOIN hrm_performance_assessment_stage s
            ON s.assessment_id = m.template_params ->> '$.assessmentId' AND s.name = m.template_params ->> '$.stageName'
        WHERE m.template_code = 'hrm_performance_task_pending' AND s.status = 2 AND m.create_time >= %s
        UNION SELECT m.id FROM system_notify_message m JOIN hrm_employee e ON e.user_id = m.user_id
            JOIN hrm_salary_slip s ON s.employee_id = e.id AND s.year = m.template_params ->> '$.year' AND s.month = m.template_params ->> '$.month'
        WHERE m.template_code = 'hrm_salary_slip_sent' AND s.read_status = 0
        UNION SELECT m.id FROM system_notify_message m JOIN hrm_recruit_candidate c ON c.name = m.template_params ->> '$.candidateName'
            JOIN hrm_recruit_interview i ON i.candidate_id = c.id AND i.stage_number = m.template_params ->> '$.stageNumber'
        WHERE m.template_code = 'hrm_recruit_interview_arranged' AND m.create_time >= %s AND i.interview_time > %s''',
        recent, at(lib.next_workday(TODAY, -1), '12:00'), NOW)] or [0]
    sql('UPDATE system_notify_message SET read_status = 0, read_time = NULL, update_time = create_time WHERE id IN %s', tuple(unread))
    sql("UPDATE system_notify_message SET update_time = read_time WHERE template_code LIKE 'hrm\\_%' AND read_time IS NOT NULL")

    # 操作日志是异步写的，等它写完
    written = lambda: one("SELECT COUNT(*) AS n FROM system_operate_log WHERE type LIKE 'HRM %'")['n']
    count = written()
    while time.sleep(0.5) or count != written():
        count = written()
    sql("UPDATE system_operate_log SET create_time = %s WHERE type IN ('HRM 员工字段配置', 'HRM 招聘设置')", since)
    for kind, name, table, key, moment in LOG_SOURCES:
        sql(f'''UPDATE system_operate_log l
                JOIN (SELECT id, biz_id, ROW_NUMBER() OVER (PARTITION BY biz_id ORDER BY id) AS n FROM system_operate_log WHERE type = %s AND sub_type LIKE %s) k ON k.id = l.id
                JOIN (SELECT {key} AS biz_id, {moment} AS moment, ROW_NUMBER() OVER (PARTITION BY {key} ORDER BY id) AS n FROM {table}) t ON t.biz_id = k.biz_id AND t.n = k.n
                SET l.create_time = t.moment''', kind, name)
    for plan in plans:
        for action, moment in {'create': plan.created, **plan.moments}.items():
            sql("UPDATE system_operate_log SET create_time = %s WHERE type = 'HRM 绩效计划' AND biz_id = %s AND sub_type = %s",
                moment, plan.id, PLAN_LOGS.get(action, '创建绩效计划'))
    changed = past(earlier(8), '16:00')
    sql("UPDATE system_operate_log SET create_time = %s WHERE type = 'HRM 员工参保信息' AND sub_type = '设置员工参保方案'", changed)
    sql("UPDATE system_operate_log SET update_time = create_time WHERE type LIKE 'HRM %'")
    # 两个列表都按编号倒序显示，按时间重新排一遍编号
    for table, mine in (('system_notify_message', "template_code LIKE 'hrm\\_%'"), ('system_operate_log', "type LIKE 'HRM %'")):
        columns = ', '.join(sorted(lib._columns(table) - {'id'}))
        sql(f'''CREATE TEMPORARY TABLE sorted SELECT * FROM {table} WHERE {mine};
                DELETE FROM {table} WHERE {mine};
                INSERT INTO {table} ({columns}) SELECT {columns} FROM sorted ORDER BY create_time, id''')
    log(f'站内信 {one("SELECT COUNT(*) AS n FROM system_notify_message WHERE template_code LIKE %s", "hrm%")["n"]} 条，未读 {len(unread)} 条；操作日志 {count} 条')
