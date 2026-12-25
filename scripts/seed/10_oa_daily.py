"""日常办公：考勤打卡、公告、任务、日程、计划、工作汇报、笔记、外部联系人、讨论和企业云盘。

内容在 data/oa_daily.py。记录由当事人自己的账号通过接口创建，创建之后把时间改到过去；
只有历史打卡（接口只能记“现在”）、已读状态和浏览次数直接写数据库。

重复执行：先删掉自己上次写的，再按“今天”重新造一遍。公告、任务、日程、笔记、讨论按“发布人加标题”认，
联系人按手机号认，计划按标签和写法认，汇报按单号认，打卡按虚构的 IP 认，云盘文件按上传目录认；使用者自己新建的都保留。
邮箱没有配置账号，页面会显示去绑定的入口，不需要数据。
"""
import collections
import datetime as dt
import functools
import importlib.util
import io
import math
import pathlib
import random
import re
import zipfile
from xml.sax.saxutils import escape

import lib
from lib import api, at, log, rows, user_id

HERE = pathlib.Path(__file__).parent


def load(file):
    """按文件名加载旁边的脚本或数据。"""
    spec = importlib.util.spec_from_file_location(re.sub(r'\W', '_', file), HERE / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


D = load('data/oa_daily.py')

UPLOADS = 'oa/daily'  # 本模块上传的文件都放在这个目录，重跑时据此清理
OFFICE_IP, FIELD_IP = '10.20.3.', '198.51.100.'  # 办公室内网，外出时的手机网络（文档专用的示例地址段）
CLOCK_IN, CLOCK_OUT = 1, 2  # 打卡类型
ON_TIME, LATE, EARLY = 1, 2, 3  # 打卡结果
WORK_BEGIN, WORK_END = dt.time(8), dt.time(17)  # 与后端 yudao.oa.attendance 的配置一致
PUNCH_DAYS = 60
DAILY, WEEKLY, MONTHLY = 1, 2, 3  # 计划和汇报的类型
BOSS = 'chenyu'

fixes = []  # 攒起来一起执行的 SQL


# ---------- 日期 ----------

TODAY = lib.today()
_real = dt.datetime.now().replace(microsecond=0)
NOW = _real if TODAY == _real.date() else at(TODAY, '18:00')  # 用 SEED_TODAY 固定日期时，当作那天 18:00
BASE = TODAY if lib.is_workday(TODAY) else lib.next_workday(TODAY, -1)  # 内容里的第 0 个工作日


@functools.lru_cache(None)
def on(days):
    """第 days 个工作日，0 是今天；今天休息时，0 是刚过去的那个工作日。"""
    return lib.next_workday(BASE, days) if days else BASE


@functools.lru_cache(None)
def index_of(date):
    """on() 的反函数：date 是第几个工作日。"""
    step, count = (1, 0) if date >= BASE else (-1, 0)
    current = BASE
    while current != date:
        current = lib.next_workday(current, step)
        count += step
        lib.check(abs(count) < 400, f'{date} 不是工作日')
    return count


def weekday_of(date):
    return '周' + '一二三四五六日'[date.weekday()]


def named_days():
    """内容里用名字表示的日期。"""
    days = {'saturday': lib.day((5 - TODAY.weekday()) % 7), 'sunday': lib.day((6 - TODAY.weekday()) % 7)}
    released = on(-26)
    days['launch'] = released + dt.timedelta(days=(5 - released.weekday()) % 7 or 7)
    days['freeze'] = min(lib.week(0)[4], on(1))
    days['visit'] = next(day for day in lib.week(1)[1:] if lib.is_workday(day))
    days['talks'] = next(day for day in lib.week(1) if lib.is_workday(day))
    # 下一个日期固定的节日，连同相邻的周末和假日
    names = {(1, 1): '元旦', (5, 1): '劳动节', (10, 1): '国庆节'}
    start = next(lib.day(n) for n in range(1, 400) if (lib.day(n).month, lib.day(n).day) in names)
    days['holiday'], days['eve'], days['back'] = start, lib.next_workday(start, -1), lib.next_workday(start)
    days['holiday_end'] = days['back'] - dt.timedelta(days=1)
    days['holiday_name'] = names[start.month, start.day]
    # 展会连续两天，不跨周末；沙龙和展会错开；年会在四周以后那一周的周五
    first = next(n for n in range(15, 20) if (on(n + 1) - on(n)).days == 1)
    days['expo'], days['expo_end'], days['salon'] = on(first), on(first + 1), on(12)
    days['party'] = on(20) + dt.timedelta(days=4 - on(20).weekday())
    return days


DAYS = named_days()
HOLIDAY_SOON = (DAYS['holiday'] - TODAY).days <= 30


def timely(content):
    """去掉还不到时候的内容：离下一个节日超过一个月时，不提放假。"""
    return [row for row in content if HOLIDAY_SOON or not re.search(r"'eve'|'holiday'|\{holiday", repr(row))]


def day_of(spot):
    """内容里的日期写法 → 日期：相对工作日数、(周, 星期)、(日期名, 之后第几个工作日)、日期名、用户名（入职日）。"""
    if isinstance(spot, int):
        return on(spot)
    if isinstance(spot, tuple):
        if isinstance(spot[0], str):
            return lib.next_workday(DAYS[spot[0]], spot[1]) if spot[1] else DAYS[spot[0]]
        return lib.week(spot[0])[spot[1]]
    return DAYS[spot] if spot in DAYS else lib.person(spot)['joined']


def fill(text):
    """把正文里的 {日期} 换成“12 月 26 日”。前面紧挨着汉字时空一格，后面是汉字时不空。"""
    def value(match):
        before, key = match.groups()
        if key.endswith('_week'):
            return before + weekday_of(DAYS[key[:-5]])
        found = DAYS[key] if key in DAYS else on(int(key))
        if isinstance(found, str):
            return before + found
        return before + (' ' if before else '') + f'{found.month} 月 {found.day} 日'
    text = re.sub(r'([\u4e00-\u9fff]?)\{([+-]?\d+|[a-z_]+)\}', value, text)
    return re.sub(r'(月 \d+ 日) (?=[\u4e00-\u9fff])', r'\1', text)


# ---------- 公用 ----------

def dice(*key):
    """同样的内容每次得到同样的随机数。"""
    return random.Random(' '.join(map(str, key)))


def between(date, start, end, rnd):
    """某天 start 到 end 之间的一个时刻，不晚于现在。"""
    first, last = at(date, start), min(at(date, end), NOW - dt.timedelta(minutes=3))
    return first + dt.timedelta(seconds=rnd.randrange(max(1, int((last - first).total_seconds()))))


def seconds(moment, rnd):
    """给整分的时刻补上秒数，不晚于现在。"""
    return min(moment + dt.timedelta(seconds=rnd.randrange(60)), NOW - dt.timedelta(minutes=1))


def fix(table, where, **changes):
    """记下一处要改的字段，由 flush() 一起执行；where 是编号或字段字典。"""
    where = {'id': where} if isinstance(where, (int, str)) else where
    pairs = ', '.join(f'`{name}` = {lib.quote(value)}' for name, value in changes.items())
    picked = ' AND '.join(f'`{name}` {"IN" if isinstance(value, (tuple, set)) else "="} {lib.quote(value)}'
                          for name, value in where.items())
    fixes.append(f'UPDATE {table} SET {pairs} WHERE {picked}')


def stamp(table, where, created, updated=None, **changes):
    """改创建时间和更新时间，顺带改其他字段。"""
    fix(table, where, create_time=created, update_time=updated or created, **changes)


def flush():
    for start in range(0, len(fixes), 400):
        lib.sql(';\n'.join(fixes[start:start + 400]))
    fixes.clear()


def drop(table, ids, children=()):
    """删掉自己上次写的记录和它们的下级记录；children 是 [(表, 关联字段)]。"""
    ids = tuple(ids)
    if ids:
        lib.sql(';\n'.join(f'DELETE FROM {name} WHERE {field} IN {lib.quote(ids)}'
                           for name, field in [*children, (table, 'id')]))


def mine(table, pairs):
    """按“发布人加标题”找出自己上次写的记录。标题里的日期每次不同，匹配时当作任意文字。"""
    wanted = collections.defaultdict(list)
    for owner, title in pairs:
        pattern = '.+'.join(re.escape(part) for part in re.split(r' ?\{[^{}]+\} ?', title))
        wanted[str(user_id(owner))].append(re.compile(pattern))
    return [row['id'] for row in rows(f'SELECT id, creator, title FROM {table} WHERE deleted = 0')
            if any(pattern.fullmatch(str(row['title'])) for pattern in wanted[str(row['creator'])])]


def ids_of(names):
    return [user_id(name) for name in names]


def everyone(*without):
    return [person['username'] for person in lib.people() if person['username'] not in without]


def leader(username):
    """直接上级：部门负责人；本人就是负责人时是陈屿。"""
    head = lib.person(username)['leader_id']
    found = next(person['username'] for person in lib.people() if person['id'] == head)
    return BOSS if found == username else found


def lines(text):
    return [line.strip() for line in text.strip().splitlines() if line.strip()]


def html(text):
    """正文写法转成编辑器使用的 HTML。"""
    out, items = [], []

    def close():
        if items:
            out.append('<ul>' + ''.join(f'<li>{item}</li>' for item in items) + '</ul>')
            items.clear()
    for line in lines(fill(text)):
        if line.startswith('- '):
            items.append(escape(line[2:]))
            continue
        close()
        out.append(f'<h3>{escape(line[3:])}</h3>' if line.startswith('## ') else f'<p>{escape(line)}</p>')
    close()
    return ''.join(out)


# ---------- 考勤 ----------

def approvals():
    """已经批准的请假、出差和加班，让打卡、日报和它们对得上。

    内容取自 11_oa_approval 的安排（它排在后面执行，这时单据可能还没有写进数据库），再加上使用者自己提交并通过的。
    返回 away 整天不在的日期、morning 上午不在的日期、afternoon 下午不在的日期、overtime 加班的起止时刻，
    以及 along：陪别人出差的日期和地点，这些天用手机打外出卡。
    """
    away, morning, afternoon, overtime, along = (collections.defaultdict(dict) for _ in range(5))
    module = load('11_oa_approval.py')
    plan = module.D
    for user, dates in module.away().items():
        away[user].update(dict.fromkeys(dates, True))
    for user, _, _, _, begin, length, _, _, steps in plan.LEAVES:
        if length in ('上午', '下午') and module.settled(steps):
            (morning if length == '上午' else afternoon)[user][plan.on(begin)] = True
    for user, _, _, _, date, start, end, _, _, steps in plan.OVERTIMES:
        if module.settled(steps):
            overtime[user][plan.on(date)] = start, end
    names = {person['name']: person['username'] for person in lib.people()}
    for _, user, _, _, begin, length, city, _, _, friends, *_, steps in plan.TRAVELS:
        for friend in friends.split('、') if module.settled(steps) and friends else []:
            for date in module.span(*module.trip_dates(begin, length)):
                along[names[friend]][date] = f'{city}，和{lib.person(user)["name"]}一起出差'
    written = {(user, text) for user, *_, title, reason, _ in plan.LEAVES for text in (title, reason)}
    written |= {(row[1], row[8]) for row in plan.TRAVELS}
    users = {str(person['id']): person['username'] for person in lib.people()}
    for table in ('oa_leave_apply', 'oa_travel_apply'):
        for row in rows(f'SELECT creator, reason, start_time, end_time FROM {table} WHERE deleted = 0 AND status = 2'):
            user = users.get(str(row['creator']))
            first, last = (dt.datetime.fromisoformat(str(row[key])) for key in ('start_time', 'end_time'))
            if user and (user, row['reason']) not in written and (last - first).total_seconds() > 5 * 3600:
                away[user].update({first.date() + dt.timedelta(days=n): True for n in range((last.date() - first.date()).days + 1)})
    return away, morning, afternoon, overtime, along


def leave_plan():
    try:
        return approvals()
    except Exception as error:  # noqa: BLE001 那个模块不在或改了结构时，打卡照常生成，只是避不开请假
        log(f'读不到 11_oa_approval 的安排，打卡按没有请假和出差生成：{error!r}')
        return tuple(collections.defaultdict(dict) for _ in range(5))


def attendance(leave):
    """最近 60 个工作日的打卡。今天只有上午的打卡，林晓今天没有打，留着演示首页的打卡。"""
    away, morning, afternoon, overtime, along = leave
    lib.sql('DELETE FROM oa_attendance WHERE type IN (1, 2) AND (attendance_ip LIKE %s OR attendance_ip LIKE %s)',
            OFFICE_IP + '%', FIELD_IP + '%')
    kept = {(row['user_id'], row['type'], row['day']) for row in rows(
        'SELECT user_id, type, CAST(DATE(attendance_time) AS CHAR) AS day FROM oa_attendance WHERE deleted = 0')}
    records, count = [], collections.Counter()

    def punch(user, kind, moment, address, remark=''):
        if (user_id(user), kind, str(moment.date())) in kept:  # 使用者自己打过的不重复
            return
        status = ON_TIME
        if lib.is_workday(moment.date()):
            if kind == CLOCK_IN and moment.time() > WORK_BEGIN:
                status = LATE
            elif kind == CLOCK_OUT and moment.time() < WORK_END:
                status = EARLY
        records.append({'user_id': user_id(user), 'type': kind, 'status': status, 'attendance_time': moment,
                        'attendance_ip': address, 'remark': remark or None, 'create_time': moment,
                        'creator': str(user_id(user)), 'updater': str(user_id(user))})
        count[['', '正常', '迟到', '早退'][status]] += 1
        count['外出'] += bool(remark)

    for order, user in enumerate(everyone()):
        habit = dice('打卡', user)
        ahead, stay = habit.randint(4, 21), habit.randint(6, 55)  # 平时提前几分钟到，下班后多待几分钟
        office, mobile = f'{OFFICE_IP}{20 + order}', f'{FIELD_IP}{20 + order}'
        field = {**along[user], **{day_of(spot): place for spot, place in D.FIELD.get(user, [])}}
        for date in lib.workdays(PUNCH_DAYS):
            if date < lib.person(user)['joined'] or date in away[user]:
                continue
            rnd = dice('打卡', user, date)
            luck = rnd.random()
            place = field.get(date)
            address, remark = (mobile, f'外出：{place}') if place else (office, '')
            arrive = at(date, '08:00') - dt.timedelta(minutes=min(48, max(1, rnd.gauss(ahead, 5))), seconds=rnd.randrange(60))
            depart = at(date, '17:00') + dt.timedelta(minutes=max(1, rnd.gauss(stay, 14)), seconds=rnd.randrange(60))
            if luck < 0.035:  # 迟到，多数在一刻钟以内
                arrive = at(date, '08:00') + dt.timedelta(minutes=rnd.choice((2, 4, 5, 7, 9, 12, 16, 24, 38)), seconds=rnd.randrange(60))
            elif 0.05 < luck < 0.062:  # 早退
                depart = at(date, '17:00') - dt.timedelta(minutes=rnd.choice((8, 15, 25, 40, 55)), seconds=rnd.randrange(60))
            if date in morning[user]:
                arrive = None
            if date in afternoon[user]:
                depart = at(date, '12:00') + dt.timedelta(minutes=rnd.randint(4, 20))
            if date in overtime[user]:
                start, end = overtime[user][date]
                depart = at(date, end if end > start else '23:40') + dt.timedelta(minutes=rnd.randint(2, 12), seconds=rnd.randrange(60))
            if 0.10 < luck < 0.108:  # 忘记打上班卡
                arrive = None
            elif 0.12 < luck < 0.132 or date == TODAY:  # 忘记打下班卡；今天只留上午的
                depart = None
            if date == TODAY and (user == 'admin' or luck > 0.9):
                arrive = None
            if arrive and arrive < NOW:
                punch(user, CLOCK_IN, arrive, address, remark)
            if depart and depart < NOW:
                punch(user, CLOCK_OUT, depart, address, remark)
        for date, (start, end) in overtime[user].items():  # 周末到公司加班，也打卡；跨过零点的在家远程做
            if not lib.is_workday(date) and start < end and at(date, end) < NOW:
                rnd = dice('周末', user, date)
                punch(user, CLOCK_IN, at(date, start) - dt.timedelta(minutes=rnd.randint(3, 14), seconds=rnd.randrange(60)), office)
                punch(user, CLOCK_OUT, at(date, end) + dt.timedelta(minutes=rnd.randint(2, 14), seconds=rnd.randrange(60)), office)
    records.sort(key=lambda record: record['attendance_time'])
    for start in range(0, len(records), 500):
        lib.insert('oa_attendance', records[start:start + 500])
    log(f'打卡 {len(records)} 条：' + '，'.join(f'{name} {number}' for name, number in count.items() if name))


# ---------- 公告 ----------

def announcements(topics):
    drop('oa_announcement', mine('oa_announcement', [(row[0], row[6]) for row in D.ANNOUNCEMENTS]),
         [('oa_announcement_receiver', 'announcement_id')])
    unread = 0
    for who, spot, clock, kind, priority, top, title, body, topic in sorted(timely(D.ANNOUNCEMENTS), key=lambda row: day_of(row[1])):
        rnd = dice('公告', title)
        created = seconds(at(day_of(spot), clock), rnd)
        number = api(who, 'POST', '/oa/announcement/create', {
            'type': kind, 'priority': priority, 'title': fill(title), 'content': html(body), 'top': top,
            'url': f'/oa/discussion/detail/{topics[topic]}' if topic else ''})
        stamp('oa_announcement', number, created)
        fix('oa_announcement_receiver', {'announcement_id': number}, create_time=created, update_time=created)
        # 时间越久，读过的人越多；方舟和林晓只留下指定的几条没读
        age = (NOW - created).total_seconds() / 86400
        share = 0.55 if age < 2 else 0.8 if age < 5 else 0.92 if age < 15 else 1
        readers = []
        for row in rows('SELECT receiver_user_id AS id FROM oa_announcement_receiver WHERE announcement_id = %s', number):
            name = next(person['username'] for person in lib.people() if person['id'] == row['id'])
            if title not in D.UNREAD[name] if name in D.UNREAD else rnd.random() < share:
                readers.append(row['id'])
                moment = min(created + dt.timedelta(minutes=rnd.randint(4, 900)), NOW)
                fix('oa_announcement_receiver', {'announcement_id': number, 'receiver_user_id': row['id']}, read_status=1, update_time=moment)
            else:
                unread += 1
    flush()
    log(f'公告 {len(timely(D.ANNOUNCEMENTS))} 条，未读 {unread} 人次')


# ---------- 任务 ----------

def tasks():
    drop('oa_task', mine('oa_task', [(row[0], row[4]) for row in D.TASKS]),
         [('oa_task_receiver', 'task_id'), ('oa_task_log', 'task_id')])
    numbers = []
    for who, receivers, ago, due, title, text, feedback, options in sorted(timely(D.TASKS), key=lambda row: row[2]):
        rnd = dice('任务', who, title)
        receivers = everyone(BOSS) if receivers == D.EVERYONE else receivers
        published = between(on(ago), '08:40', '11:30' if any(spot == ago for _, spot, *_ in feedback) else '16:20', rnd)
        end = at(day_of('sunday'), '00:30') if due == 'night' else at(day_of(due), '16:00' if due == 'saturday' else '17:00')
        number = api(who, 'POST', '/oa/task/create', {
            'type': options.get('type', 1), 'status': 1, 'top': options.get('top', False), 'canceled': False, 'title': title,
            'description': fill(text), 'startTime': at(on(ago), '09:00'), 'endTime': end, 'receiverUserIds': ids_of(receivers)})
        if 'rest' in options:  # 没有单独写的接收人，都已经提交
            known = {name for name, *_ in feedback}
            feedback = feedback + [(name, rnd.randint(ago + 2, -2), options['rest'], rnd.choice(('已提交。', '已填好，请查看。', '已提交，数字都核对过。')))
                                   for name in receivers if name not in known]
        moment, last = published, {}
        for name, spot, status, content in sorted(feedback, key=lambda row: row[1]):
            api(name, 'POST', '/oa/task/feedback', {'taskId': number, 'publisher': name == who and status == D.DONE, 'status': status, 'content': content})
            earliest = max(moment + dt.timedelta(minutes=rnd.randint(6, 40)), at(on(spot), '08:30') + dt.timedelta(minutes=rnd.randint(0, 420)))
            moment = min(earliest, max(moment, at(on(spot), '17:50')) + dt.timedelta(minutes=1), NOW)
            entry = rows('SELECT MAX(id) AS id FROM oa_task_log WHERE task_id = %s', number)[0]['id']
            stamp('oa_task_log', entry, moment)
            for person in receivers if status == D.DONE else [name]:
                last[person] = moment
        for name in receivers:
            fix('oa_task_receiver', {'task_id': number, 'user_id': user_id(name)}, create_time=published, update_time=last.get(name, published))
        changes = {'comment': options['comment']} if 'comment' in options else {}
        if options.get('canceled'):
            changes['canceled'], moment = True, max(moment, between(on(ago + 2), '10:00', '16:00', rnd))
        stamp('oa_task', number, published, moment, publish_time=published, **changes)
        numbers.append(number)
    flush()
    names = dict(enumerate(('待接收', '已接收', '进行中', '已提交', '已完成'), 1))
    found = rows('SELECT canceled, status, COUNT(*) AS n FROM oa_task WHERE id IN %s GROUP BY canceled, status ORDER BY canceled, status', tuple(numbers))
    log(f'任务 {len(numbers)} 个：' + '，'.join(f'{"取消前" if row["canceled"] else ""}{names[row["status"]]} {row["n"]}' for row in found))


# ---------- 日程 ----------

def schedules():
    drop('oa_schedule', mine('oa_schedule', [(row[0], row[4]) for row in D.SCHEDULES]), [('oa_schedule_participant', 'schedule_id')])
    count = 0
    for who, spot, start, end, title, text, members, options in timely(D.SCHEDULES):
        for place in [spot, *options.get('repeat', [])]:
            date = day_of(place)
            if isinstance(place, tuple) and place[1] < 5 and not lib.is_workday(date):
                continue  # 工作日的安排遇到节日就不排
            begin = at(date, start)
            finish = at(day_of(options['until']) if 'until' in options else date, end)
            finish += dt.timedelta(days=finish <= begin)
            others = [name for name in (everyone(who, BOSS) if members == D.EVERYONE else dict.fromkeys(members)) if name != who]
            remind = options.get('remind', True)
            number = api(who, 'POST', '/oa/schedule/create', {
                'type': options.get('type', 1), 'priority': options.get('priority', D.NORMAL), 'title': fill(title),
                'description': fill(text or '对照季度初的目标，先听本人说，再给结论。'), 'startTime': begin, 'endTime': finish,
                'remind': remind, 'participantUserIds': ids_of(others)})
            rnd = dice('日程', who, title, place)
            planned = min(date, lib.next_workday(TODAY))  # 提前几天约好
            created = between(lib.next_workday(planned, -rnd.randint(2, 5)), '09:00', '17:30', rnd)
            stamp('oa_schedule', number, created, reminded=remind and begin < NOW)
            for name in others:
                seen = begin < NOW or rnd.random() < 0.75
                moment = min(created + dt.timedelta(minutes=rnd.randint(5, 700)), NOW) if seen else None
                stamp('oa_schedule_participant', {'schedule_id': number, 'user_id': user_id(name)}, created, moment, read_status=seen, read_time=moment)
            count += 1
    flush()
    log(f'日程 {count} 个')


# ---------- 每个人手上的工作 ----------

Item = collections.namedtuple('Item', 'start end name result')


def work_of(user):
    found = []
    for line in lines(D.WORK[user]):
        start, end, rest = line.split(' ', 2)
        name, _, result = rest.partition(' | ')
        found.append(Item(int(start), int(end), name, result))
    return found


def progress(item, day):
    """到第 day 个工作日下班时的进度，十的倍数；没有写结果的最多到九成。"""
    done = (min(day, item.end) - item.start + 1) / (item.end - item.start + 1)
    if day >= item.end and item.result:
        return 100
    return min(90, max(10, math.floor(done * 10) * 10))


def active(items, first, last, limit):
    """first 到 last 之间做过的事，先放快要做完的。"""
    found = [item for item in items if item.start <= last and item.end >= first]
    return sorted(found, key=lambda item: (item.end, item.start))[:limit]


def spaced(name):
    """接在汉字后面用：以数字或字母开头时空一格。"""
    return ' ' + name if re.match(r'[A-Za-z0-9]', name) else name


def sentence(item, first, last):
    """汇报里的一句话。"""
    share = progress(item, last)
    if share == 100:
        return f'{item.name}已完成，{item.result}。'
    if item.start >= first and last - item.start < 2:
        return f'开始做{spaced(item.name)}。'
    return f'{item.name}完成约 {share}%。'


def bullets(texts):
    return '\n'.join(f'{number}. {text}' for number, text in enumerate(texts, 1))


def group(user):
    """CHORES、OBSTACLES 按部门分，三个研发小组合在一起。"""
    dept = lib.person(user)['dept']
    return dept if dept in D.CHORES else '技术研发部'


def expand(text, rnd):
    """{18-34} 取区间里的一个数。"""
    return re.sub(r'\{(\d+)-(\d+)\}', lambda match: str(rnd.randint(int(match.group(1)), int(match.group(2)))), text)


# ---------- 计划 ----------

def plans(leave):
    # 自己写的计划：标签是这个人固定的那一个，第一行是“1. 某件事，完成”或“推进到 40%”
    labels = {str(user_id(user)): label for user, label in D.LABELS.items()}
    drop('oa_plan', [row['id'] for row in rows('SELECT id, creator, label, content FROM oa_plan WHERE deleted = 0')
                     if row['label'] == labels.get(str(row['creator'])) and re.match(r'1\. .+，(完成|推进到 \d+%)\n', row['content'])])
    away = leave[0]
    count, comments = collections.Counter(), 0

    def add(user, kind, first, last, limit, created):
        """first、last 是日期；计划在开始那天早上写，已经过去的写了总结。"""
        nonlocal comments
        rnd = dice('计划', user, kind, first)
        days = [day for day in (first + dt.timedelta(days=n) for n in range((last - first).days + 1)) if lib.is_workday(day)]
        begin, end = index_of(days[0]), index_of(days[-1])
        items = active(work_of(user), begin, end, limit)
        if not items or created > NOW:
            return
        if kind == DAILY:  # 每天换一件事打头
            items = items[begin % len(items):] + items[:begin % len(items)]
        texts = [f'{item.name}，{"完成" if progress(item, end) == 100 else f"推进到 {progress(item, end)}%"}' for item in items]
        texts += rnd.sample(D.ROUTINES[group(user)], 1 if kind == DAILY else 2)
        over = at(last, '17:30') < NOW and (user in ('admin', 'fangzhou') or rnd.random() > 0.05)  # 少数人忘了收尾
        done = sum(progress(item, end) == 100 for item in items)
        summary = ''
        if over:
            summary = f'{len(items)} 项全部完成。' if done == len(items) > 1 else f'{len(items)} 项中完成 {done} 项。' if 0 < done < len(items) else ''
            summary += ''.join(sentence(item, begin, end) for item in items[:3])
            summary += '其余按计划推进。' if len(summary) < 20 else ''
        number = api(user, 'POST', '/oa/plan/create', {
            'type': kind, 'status': 2 if over else 1, 'title': items[0].name + (f' 等 {len(items)} 项' if len(items) > 1 else ''),
            'label': D.LABELS[user], 'content': bullets(texts), 'summary': summary, 'fileUrls': [],
            'startTime': at(first, '00:00'), 'endTime': at(last, '23:59')})
        updated = between(last, '16:40', '18:20', rnd) if over else created
        # 日计划很少点评；周计划和月计划大约一半有上级的点评
        if user != BOSS and rnd.random() < (0.12 if kind == DAILY else 0.5):
            choices = [text for text in D.COMMENTS[kind] if len(items) > 2 or not re.search('第.项|前.项', text)]
            api(leader(user), 'PUT', '/oa/plan/add-comment', {'id': number, 'comment': rnd.choice(choices)})
            updated = max(updated, min(created + dt.timedelta(minutes=rnd.randint(40, 600)), NOW))
            comments += 1
        stamp('oa_plan', number, created, updated)
        count[kind] += 1

    for user in D.WORK:
        joined = lib.person(user)['joined']
        steady = user in ('admin', 'fangzhou', *D.HEADS)
        # 最近五个工作日的日计划：九成的人会写
        for date in lib.workdays(5):
            rnd = dice('日计划', user, date)
            if user != BOSS and date not in away[user] and rnd.random() < (1 if user in ('admin', 'fangzhou') else 0.86):
                add(user, DAILY, date, date, 3, seconds(at(date, '08:06') + dt.timedelta(minutes=rnd.randrange(64)), rnd))
        # 最近六周的周计划
        for offset in range(-5, 1):
            days = [day for day in lib.week(offset) if lib.is_workday(day)]
            rnd = dice('周计划', user, days[0])
            if days[0] >= joined and (steady or rnd.random() < 0.72):
                add(user, WEEKLY, days[0], lib.week(offset)[6], 5, seconds(at(days[0], '08:20') + dt.timedelta(minutes=rnd.randrange(150)), rnd))
        # 上个月和这个月的月计划
        for first in month_starts(2):
            start = first if lib.is_workday(first) else lib.next_workday(first)
            if start >= joined and (steady or dice('月计划', user, first).random() < 0.6):
                add(user, MONTHLY, first, month_end(first), 8, seconds(at(start, '09:10') + dt.timedelta(minutes=dice(user, first).randrange(200)), dice(user)))
    # 一项因为安排有变而取消的计划
    row = rows('SELECT id FROM oa_plan WHERE creator = %s AND type = 2 AND status = 2 ORDER BY create_time LIMIT 1', str(user_id('jiangwen')))
    if row:
        fix('oa_plan', row[0]['id'], status=3, summary='这一周改为支持新版排班上线后的客户反馈，原来的安排顺延到下一周。')
    flush()
    log(f'计划：日 {count[DAILY]}、周 {count[WEEKLY]}、月 {count[MONTHLY]}，点评 {comments} 条')


def month_starts(count):
    """最近 count 个月的第一天，从早到晚。"""
    found, first = [], TODAY.replace(day=1)
    for _ in range(count):
        found.append(first)
        first = (first - dt.timedelta(days=1)).replace(day=1)
    return found[::-1]


def month_end(first):
    return (first + dt.timedelta(days=31)).replace(day=1) - dt.timedelta(days=1)


# ---------- 工作汇报 ----------

SERIAL = '8'  # 单号末六位以 8 开头，和接口生成的（从 000001 起）分开


def work_reports(leave):
    lib.sql("DELETE FROM oa_work_report WHERE no REGEXP '^WR[0-9]{8}%s[0-9]{5}$'" % SERIAL)
    taken = {(str(row['creator']), row['type'], str(row['start_time'])[:10]) for row in rows(
        'SELECT creator, type, start_time FROM oa_work_report WHERE deleted = 0')}
    away = leave[0]
    serial, count, waiting = collections.Counter(), collections.Counter(), []

    def add(user, kind, first, last, created, body, submit=True):
        if (str(user_id(user)), kind, str(first)) in taken or created > NOW:
            return
        number = api(user, 'POST', '/oa/work-report/create', {
            'type': kind, 'startTime': at(first, '00:00'), 'endTime': at(last, '23:59:59'), 'fileUrls': [], 'remark': '', **body})
        if submit:
            api(user, 'PUT', '/oa/work-report/submit', params={'id': number})
        serial[created.date()] += 1
        waiting.append((number, created))
        count[kind if submit else 'draft'] += 1

    for user in D.WORK:
        items, joined, rnd = work_of(user), lib.person(user)['joined'], dice('汇报', user)
        lively = user in ('admin', 'fangzhou')  # 演示用的两个账号，很少漏写

        def body(first, last, limit, rnd):
            """first、last 是工作日序号。"""
            now = active(items, first, last, limit)
            after = active(items, last + 1, last + max(1, last - first + 1), limit)
            chores = [expand(text, rnd) for text in rnd.sample(D.CHORES[group(user)], 1 if first == last else 2)]
            trouble = rnd.choice(D.OBSTACLES[group(user)]) if rnd.random() < 0.24 else ''
            return {
                'summary': ''.join(sentence(item, first, last) for item in now) + (chores[0] + '。' if first != last or not now or rnd.random() < 0.6 else ''),
                'plan': bullets([f'{"开始做" if item.start > last else "继续"}{spaced(item.name)}' for item in after] or ['处理日常工作']),
                'problem': trouble,
                'workItems': [{'content': item.name + (f'：{item.result}' if progress(item, last) == 100 else ''), 'progress': progress(item, last)}
                              for item in now] + [{'content': chores[-1], 'progress': 100}],
                'planItems': [{'content': item.name} for item in after] or [{'content': '处理日常工作'}],
            }

        # 日报：上个月一号到今天
        if user != BOSS:
            for date in lib.workdays(50):
                if date < month_starts(2)[0] or date < joined or date in away[user] or (user == 'admin' and date == TODAY):
                    continue
                spot = dice('日报', user, date)
                luck = 1 if lively and spot.random() < 0.9 else spot.random()
                if luck < 0.05:  # 忘了写
                    continue
                moment = at(date, '17:04') + dt.timedelta(minutes=spot.randrange(86), seconds=spot.randrange(60))
                if 0.05 <= luck < 0.13:  # 第二天早上补写
                    moment = at(lib.next_workday(date), '08:05') + dt.timedelta(minutes=spot.randrange(70), seconds=spot.randrange(60))
                add(user, DAILY, date, date, moment, body(index_of(date), index_of(date), 3, spot), submit=luck >= 0.07 or date < on(-3))
        # 周报：最近十周和本周；周五下午写
        for offset in range(-10, 1):
            days = [day for day in lib.week(offset) if lib.is_workday(day) and day >= joined and day <= max(BASE, TODAY)]
            spot = dice('周报', user, lib.week(offset)[0])
            present = [day for day in days if day not in away[user]]
            if not present or index_of(days[0]) < items[0].start or (not lively and user not in D.HEADS and spot.random() < 0.06):
                continue
            last = max(day for day in lib.week(offset) if lib.is_workday(day))
            moment = at(last, '16:20') + dt.timedelta(minutes=spot.randrange(150), seconds=spot.randrange(60))
            if offset == 0 and user == 'admin':  # 林晓本周的周报还是草稿
                moment = min(moment, max(at(BASE, '15:40'), NOW - dt.timedelta(minutes=50)))
                if moment > NOW:
                    moment = at(lib.next_workday(BASE, -1), '17:20')
            add(user, WEEKLY, lib.week(offset)[0], lib.week(offset)[6], moment,
                body(index_of(days[0]), index_of(days[-1]), 5, spot), submit=not (offset == 0 and user == 'admin'))
        # 月报：今年一月到上个月。上个月按实际工作写，更早的按岗位的固定数字写
        for first in month_starts(TODAY.month if TODAY.month > 1 else 13)[:-1]:
            if user == BOSS or month_end(first) < joined or (joined > first and joined.day > 20):
                continue
            spot = dice('月报', user, first)
            days = [day for day in (first + dt.timedelta(days=n) for n in range((month_end(first) - first).days + 1)) if lib.is_workday(day)]
            moment = at(days[-1], '14:40') + dt.timedelta(minutes=spot.randrange(200), seconds=spot.randrange(60))
            if first == month_starts(2)[0]:
                content = body(max(index_of(days[0]), items[0].start), index_of(days[-1]), 7, spot)
            else:
                facts = expand(D.METRICS[user], spot).split('；')
                goals = [re.search(r'([^；{]+) \{', D.METRICS[user]).group(1), '收尾本月没有做完的事项']
                content = {'summary': '；'.join(facts) + '。', 'plan': bullets(goals), 'problem': '',
                           'workItems': [{'content': fact, 'progress': 100} for fact in facts], 'planItems': [{'content': goal} for goal in goals]}
                if spot.random() < 0.3:
                    content['problem'] = spot.choice(D.OBSTACLES[group(user)])
            add(user, MONTHLY, first, month_end(first), moment, content)

    serial.clear()
    for number, created in sorted(waiting, key=lambda pair: pair[1]):
        serial[created.date()] += 1
        stamp('oa_work_report', number, created, no=f'WR{created:%Y%m%d}{SERIAL}{serial[created.date()]:05d}')
    flush()
    log(f'汇报：日报 {count[DAILY]}、周报 {count[WEEKLY]}、月报 {count[MONTHLY]}、草稿 {count["draft"]}')


# ---------- 笔记 ----------

def ensure_categories(table, path, user, names):
    """按名称找出自己的分类，没有就新建，返回 {名称: 编号}。"""
    known = {row['name']: row['id'] for row in rows(f'SELECT id, name FROM {table} WHERE user_id = %s AND deleted = 0', user_id(user))}
    for order, name in enumerate(names, 1):
        if name not in known:
            known[name] = api(user, 'POST', path, {'name': name, 'sort': order * 10})
        stamp(table, known[name], at(max(on(-54), lib.person(user)['joined']), '09:40') + dt.timedelta(minutes=order))
    return known


def notes():
    drop('oa_note', mine('oa_note', [(row[0], row[6]) for row in D.NOTES]), [('oa_note_receiver', 'note_id')])
    owned = collections.defaultdict(dict)
    for who, category, *_ in D.NOTES:
        owned[who][category] = None
    categories = {who: ensure_categories('oa_note_category', '/oa/note-category/create', who, dict.fromkeys([*D.NOTE_CATEGORIES.get(who, []), *names]))
                  for who, names in owned.items()}
    count = shared = 0
    for who, category, kind, priority, spot, clock, title, text, options in sorted(D.NOTES, key=lambda row: day_of(row[4])):
        created = seconds(at(day_of(spot), clock), dice('笔记', title))
        if at(day_of(spot), clock) > NOW:  # 本周的安排还没有到
            continue
        files = [upload(who, name, created) for name in options.get('files', [])]
        number = api(who, 'POST', '/oa/note/create', {
            'categoryId': categories[who][category], 'type': kind, 'priority': priority, 'title': fill(title), 'content': html(text), 'fileUrls': files})
        if options.get('favorite'):
            api(who, 'PUT', '/oa/note/update-favorite', {'id': number, 'favorite': True})
        receivers = [name for name in options.get('share', []) if name != who]
        if receivers:
            api(who, 'PUT', '/oa/note/update-share', {'id': number, 'receiverUserIds': ids_of(receivers)})
            shared += 1
        stamp('oa_note', number, created)
        fix('oa_note_receiver', {'note_id': number}, create_time=created, update_time=created)
        count += 1
    flush()
    log(f'笔记 {count} 篇，共享 {shared} 篇')


# ---------- 外部联系人 ----------

def contacts():
    people = [(who, category, *row) for who, groups in D.CONTACTS.items() for category, found in groups.items() for row in found]
    # 同一个人在不同同事的通讯录里，手机号相同
    phones = {}
    for _, _, name, *_ in people:
        phones.setdefault(name, 5001 + len(phones))
    mobiles = tuple(f'1990000{number}' for number in phones.values())
    old = [row['id'] for row in rows('SELECT id FROM oa_contact WHERE deleted = 0 AND mobile IN %s', mobiles)]
    drop('oa_contact', old, [('oa_contact_share', 'contact_id')])
    numbers = {}
    for who, groups in D.CONTACTS.items():
        categories = ensure_categories('oa_contact_category', '/oa/contact-category/create', who, list(groups))
        for category, found in groups.items():
            for name, sex, alias, company, address, remark in found:
                rnd = dice('联系人', who, name)
                numbers[who, name] = api(who, 'POST', '/oa/contact/create', {
                    'categoryId': categories[category], 'name': name, 'sex': sex, 'mobile': f'1990000{phones[name]}', 'email': f'{alias}@example.com',
                    'address': address, 'companyName': company, 'companyPhone': f'000-0000{phones[name]}', 'avatar': '', 'remark': remark})
                since = index_of(first_workday(max(on(-54), lib.person(who)['joined'])))
                created = between(on(rnd.randint(since, -8)), '09:00', '17:30', rnd)
                stamp('oa_contact', numbers[who, name], created)
                stamp('oa_contact_share', {'contact_id': numbers[who, name]}, created)
    accepted = 0
    for who, name, receivers, ago, category in D.CONTACT_SHARES:
        rnd = dice('分享', who, name)
        moment = between(on(ago), '09:20', '16:30', rnd)
        fixes.append(f'UPDATE oa_contact SET create_time = LEAST(create_time, {lib.quote(moment - dt.timedelta(days=3))}) WHERE id = {numbers[who, name]}')
        api(who, 'POST', '/oa/contact/share', {'contactId': numbers[who, name], 'userIds': ids_of(receivers)})
        for receiver in receivers:
            stamp('oa_contact_share', {'contact_id': numbers[who, name], 'user_id': user_id(receiver)}, moment)
        for receiver in receivers if category else []:
            target = ensure_categories('oa_contact_category', '/oa/contact-category/create', receiver, [category])[category]
            api(receiver, 'PUT', '/oa/contact/handle-share', {'contactId': numbers[who, name], 'categoryId': target})
            fix('oa_contact_share', {'contact_id': numbers[who, name], 'user_id': user_id(receiver)},
                update_time=min(moment + dt.timedelta(minutes=rnd.randint(8, 300)), NOW))
            accepted += 1
    flush()
    log(f'外部联系人 {len(people)} 位，分享 {sum(len(row[2]) for row in D.CONTACT_SHARES)} 次，已接收 {accepted} 次')


def first_workday(date):
    return date if lib.is_workday(date) else lib.next_workday(date)


# ---------- 讨论 ----------

COLORS = ('#3370FF', '#14C0A2', '#FF8800', '#7F3BF5', '#F54A45')


def discussions():
    """返回 {标题: 编号}，公告里的“相关链接”要用。"""
    old = mine('oa_discussion', [(row[0], row[4]) for row in D.DISCUSSIONS])
    if old:  # 回复的点赞只记了回复编号，要赶在回复之前删
        lib.sql('DELETE l FROM oa_discussion_like l JOIN oa_discussion_reply r ON r.id = l.reply_id WHERE r.discussion_id IN %s', tuple(old))
    drop('oa_discussion', old, [(table, 'discussion_id') for table in ('oa_discussion_like', 'oa_discussion_reply', 'oa_vote_option', 'oa_vote_record')])
    topics, count = {}, collections.Counter()
    for who, spot, clock, kind, title, text, visits, replies, options in sorted(D.DISCUSSIONS, key=lambda row: at(day_of(row[1]), row[2])):
        rnd = dice('讨论', title)
        created = seconds(at(day_of(spot), clock), rnd)
        poll = {}
        if kind == D.POLL:  # 投票只能在有效期内进行，投完以后再改成真正的起止时间
            poll = {'voteMultiple': options.get('multiple', False), 'voteStartTime': _real - dt.timedelta(hours=1), 'voteEndTime': _real + dt.timedelta(days=1),
                    'voteOptions': [{'title': name, 'color': COLORS[order % len(COLORS)], 'sort': order + 1} for order, name in enumerate(options['options'])]}
        topics[title] = number = api(who, 'POST', '/oa/discussion/create', {'type': kind, 'title': title, 'content': html(text), 'fileUrls': [], **poll})
        last = created

        def reply(name, place, moment, content, parent=0):
            nonlocal last
            moment = seconds(at(day_of(place), moment), rnd)
            found = api(name, 'POST', '/oa/discussion-reply/create', {'discussionId': number, 'parentId': parent, 'content': content})
            stamp('oa_discussion_reply', found, moment)
            last = max(last, moment)
            count['回复'] += 1
            return found, moment

        for name, place, moment, content, *inner in replies:
            if at(day_of(place), moment) > NOW:
                continue
            root, said = reply(name, place, moment, content)
            for row in inner[0] if inner else []:
                reply(*row, parent=root)
            for fan in rnd.sample(everyone(name, BOSS), rnd.choice((0, 0, 1, 2, 3, 5))):
                like(fan, {'replyId': root}, said, rnd)
        for fan in rnd.sample(everyone(who, BOSS), options.get('likes', 0)):
            like(fan, {'discussionId': number}, created, rnd)
        if kind == D.POLL:
            choices = {row['title']: row['id'] for row in rows('SELECT id, title FROM oa_vote_option WHERE discussion_id = %s', number)}
            picked = collections.defaultdict(list)
            for option, voters in zip(options['options'], options['votes']):
                for voter in voters:
                    picked[voter].append(choices[option])
            ends = at(day_of(options['end'][0]), options['end'][1])
            for voter, chosen in picked.items():
                api(voter, 'POST', '/oa/discussion-vote/create', {'discussionId': number, 'optionIds': chosen})
                span = (min(ends, NOW) - created).total_seconds()
                moment = created + dt.timedelta(seconds=int(span * rnd.random() ** 2 * 0.9) + 60)
                stamp('oa_vote_record', {'discussion_id': number, 'user_id': user_id(voter)}, moment)
            fix('oa_vote_option', {'discussion_id': number}, create_time=created, update_time=created)
            fix('oa_discussion', number, vote_start_time=created, vote_end_time=ends)
            count['投票'] += len(picked)
        stamp('oa_discussion', number, created, last, visit_count=visits)
    flush()
    log(f'讨论 {len(topics)} 个，回复 {count["回复"]} 条，投票 {count["投票"]} 人次')
    return topics


def like(user, target, after, rnd):
    api(user, 'POST', '/oa/discussion-like/create', target)
    # 回复的点赞只记回复编号，主题的点赞只记主题编号
    where = {'reply_id': target['replyId']} if 'replyId' in target else {'discussion_id': target['discussionId']}
    stamp('oa_discussion_like', {**where, 'user_id': user_id(user)}, min(after + dt.timedelta(minutes=rnd.randint(3, 900)), NOW))


# ---------- 生成文件 ----------

def pack(parts):
    """把 {路径: 内容} 打成一个 zip，docx 和 xlsx 都是这种格式。"""
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name, content in parts.items():
            archive.writestr(name, '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + content)
    return stream.getvalue()


OFFICE = 'http://schemas.openxmlformats.org'


def office(kind, main, part, content, extra=(), links=''):
    """拼出 docx、xlsx 的公共部分。extra 是 [(路径, 内容类型, 内容)]。"""
    types = ''.join(f'<Override PartName="/{path}" ContentType="application/vnd.openxmlformats-officedocument.{type_}+xml"/>'
                    for path, type_, _ in [(main, part, content), *extra])
    folder, file = main.rsplit('/', 1)
    return pack({
        '[Content_Types].xml': f'<Types xmlns="{OFFICE}/package/2006/content-types">'
                               '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                               f'<Default Extension="xml" ContentType="application/xml"/>{types}</Types>',
        '_rels/.rels': f'<Relationships xmlns="{OFFICE}/package/2006/relationships"><Relationship Id="rId1" '
                       f'Type="{OFFICE}/officeDocument/2006/relationships/officeDocument" Target="{main}"/></Relationships>',
        f'{folder}/_rels/{file}.rels': f'<Relationships xmlns="{OFFICE}/package/2006/relationships">{links}</Relationships>',
        main: content, **{path: text for path, _, text in extra}})


def docx(title, text):
    """一份 Word 文档：标题、小标题、段落和列表。"""
    def paragraph(value, size=21, bold=False, indent=0, before=0, after=120):
        run = f'<w:rPr><w:rFonts w:eastAsia="微软雅黑"/>{"<w:b/>" if bold else ""}<w:sz w:val="{size}"/></w:rPr>'
        layout = f'<w:pPr><w:spacing w:before="{before}" w:after="{after}" w:line="360" w:lineRule="auto"/><w:ind w:left="{indent}"/></w:pPr>'
        return f'<w:p>{layout}<w:r>{run}<w:t xml:space="preserve">{escape(value)}</w:t></w:r></w:p>'
    content = [paragraph(title, 36, True, after=240)]
    for line in lines(text):
        if line.startswith('## '):
            content.append(paragraph(line[3:], 26, True, before=200))
        elif line.startswith('- '):
            content.append(paragraph('• ' + line[2:], indent=240, after=60))
        else:
            content.append(paragraph(line))
    page = '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440"/></w:sectPr>'
    return office('docx', 'word/document.xml', 'wordprocessingml.document.main',
                  f'<w:document xmlns:w="{OFFICE}/wordprocessingml/2006/main"><w:body>{"".join(content)}{page}</w:body></w:document>')


def xlsx(text):
    """一张表：第一行是加粗的表头，列宽按内容估算。"""
    table = [line.split('|') for line in lines(text)]
    widths = [min(48, 4 + max(sum(2 if ord(char) > 255 else 1 for char in row[column]) for row in table if column < len(row)))
              for column in range(len(table[0]))]

    def cell(value, row, column):
        style = ' s="1"' if row == 1 else ''
        place = f'{chr(65 + column)}{row}'
        if row > 1 and re.fullmatch(r'\d{1,9}', value):
            return f'<c r="{place}"{style}><v>{value}</v></c>'
        return f'<c r="{place}"{style} t="inlineStr"><is><t xml:space="preserve">{escape(value)}</t></is></c>'
    space = f'xmlns="{OFFICE}/spreadsheetml/2006/main"'
    sheet = (f'<worksheet {space}><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" state="frozen"/></sheetView></sheetViews><cols>'
             + ''.join(f'<col min="{n}" max="{n}" width="{width}" customWidth="1"/>' for n, width in enumerate(widths, 1)) + '</cols><sheetData>'
             + ''.join(f'<row r="{n}">' + ''.join(cell(value, n, column) for column, value in enumerate(row)) + '</row>' for n, row in enumerate(table, 1))
             + '</sheetData></worksheet>')
    styles = (f'<styleSheet {space}><fonts count="2"><font><sz val="11"/><name val="微软雅黑"/></font><font><b/><sz val="11"/><name val="微软雅黑"/></font></fonts>'
              '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>'
              '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf/></cellStyleXfs>'
              '<cellXfs count="2"><xf fontId="0" applyFont="1"/><xf fontId="1" applyFont="1"/></cellXfs></styleSheet>')
    relation = f'{OFFICE}/officeDocument/2006/relationships'
    return office('xlsx', 'xl/workbook.xml', 'spreadsheetml.sheet.main',
                  f'<workbook {space} xmlns:r="{relation}"><sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>',
                  [('xl/worksheets/sheet1.xml', 'spreadsheetml.worksheet', sheet), ('xl/styles.xml', 'spreadsheetml.styles', styles)],
                  f'<Relationship Id="rId1" Type="{relation}/worksheet" Target="worksheets/sheet1.xml"/>'
                  f'<Relationship Id="rId2" Type="{relation}/styles" Target="styles.xml"/>')


def svg(name):
    """一张平面图。"""
    title, width, height, rooms = D.FLOOR_PLANS[name]
    shades = ('#F5F6F7', '#E1EAFF', '#BACEFD')
    boxes = ''.join(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="4" fill="{shades[shade]}" stroke="#8F959E"/>'
                    f'<text x="{x + w / 2:g}" y="{y + h / 2 + 5:g}" text-anchor="middle" font-size="14" fill="#1F2329">{escape(label)}</text>'
                    for x, y, w, h, label, shade in rooms)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" font-family="PingFang SC, Microsoft YaHei, sans-serif">'
            f'<rect width="{width}" height="{height}" fill="#FFFFFF"/><text x="40" y="42" font-size="20" font-weight="600" fill="#1F2329">{escape(title)}</text>{boxes}</svg>')


def contents():
    """{文件名: 内容}，供笔记附件和云盘使用。"""
    found = {name: text for *_, files in D.DRIVE for name, _, text in files}
    return {**found, **{name: text for _, name, _, _, text in D.DRIVE_RECYCLED}}


def build(name):
    text = contents()[name]
    title, kind = name.rsplit('.', 1)
    if kind == 'svg':
        return svg(text)
    text = fill(text) if kind in ('docx', 'xlsx') else '\n'.join(line.strip() for line in text.strip().splitlines()) + '\n'
    return docx(title, text) if kind == 'docx' else xlsx(text) if kind == 'xlsx' else text


uploaded = {}  # 地址 -> 大小


def upload(user, name, created):
    content = build(name)
    content = content.encode() if isinstance(content, str) else content
    url = lib.upload(user, name, content, directory=UPLOADS)
    uploaded[url] = len(content)
    stamp('infra_file', {'url': url}, created)
    return url


# ---------- 企业云盘 ----------

def clean_uploads():
    """删掉上次上传的文件，以及引用它们的云盘文件。"""
    nodes = [row['id'] for row in rows('SELECT id FROM oa_file_node WHERE type = 1 AND url LIKE %s', f'%/{UPLOADS}/%')]
    drop('oa_file_node', nodes, [('oa_file_permission', 'node_id'), ('oa_file_favorite', 'node_id')])
    lib.sql('DELETE FROM infra_file_content WHERE path LIKE %s', UPLOADS + '/%')
    lib.sql('DELETE FROM infra_file WHERE path LIKE %s', UPLOADS + '/%')


def drive():
    names = tuple(folder for _, folder, *_ in D.DRIVE)
    known = {(str(row['creator']), row['name']): row['id'] for row in rows(
        'SELECT id, creator, name FROM oa_file_node WHERE type = 0 AND parent_id = 0 AND deleted = 0 AND status = 0 AND name IN %s', names)}
    nodes = {}

    def add(who, name, spot, parent):
        created = between(on(spot), '09:00', '17:40', dice('云盘', who, name))
        url = upload(who, name, created)
        number = api(who, 'POST', '/oa/file-node/create', {'parentId': parent, 'type': 1, 'name': name, 'url': url, 'size': uploaded[url]})
        stamp('oa_file_node', number, created)
        nodes.setdefault(name, number)
        return number

    for who, folder, shares, spot, files in D.DRIVE:
        number = known.get((str(user_id(who)), folder))
        if number:  # 文件夹沿用上次的，使用者放进去的文件不受影响
            lib.sql('DELETE FROM oa_file_permission WHERE node_id = %s', number)
        else:
            number = api(who, 'POST', '/oa/file-node/create', {'parentId': 0, 'type': 0, 'name': folder})
        nodes[folder] = number
        created = between(max(on(spot), first_workday(lib.person(who)['joined'])), '09:00', '11:00', dice('云盘', folder))
        stamp('oa_file_node', number, created)
        for subject, level in shares:
            if subject == '*':  # 共享给部门时不包含下级部门，所以每个部门各写一条
                own = lib.person(who)['dept']
                subjects = [(2, row['id']) for row in rows('SELECT id, name FROM system_dept WHERE deleted = 0 AND status = 0 AND tenant_id = 1 ORDER BY id')
                            if row['name'] != own]
                subjects += [(1, person['id']) for person in lib.people() if person['dept'] == own and person['username'] != who]
            else:
                person = next((row for row in lib.people() if row['username'] == subject), None)
                subjects = [(1, person['id']) if person else (2, lib.dept_id(subject))]
            for kind, target in subjects:
                api(who, 'POST', '/oa/file-permission/save', {'nodeId': number, 'subjectType': kind, 'subjectId': target, 'level': level, 'inherit': True})
        fix('oa_file_permission', {'node_id': number}, create_time=created, update_time=created)
        for name, day, _ in files:
            add(who, name, day, number)
    for who, name, born, gone, _ in D.DRIVE_RECYCLED:
        number = add(who, name, born, 0)
        api(who, 'PUT', '/oa/file-node/recycle', params={'id': number})
        fixes.append(f'UPDATE oa_file_node SET update_time = {lib.quote(between(on(gone), "10:00", "17:00", dice(name)))} WHERE id = {number}')
    flush()
    for who, wanted in D.DRIVE_FAVORITES.items():
        lib.sql('DELETE FROM oa_file_favorite WHERE user_id = %s AND node_id IN %s', user_id(who), tuple(nodes[name] for name in wanted))
        for name in wanted:
            api(who, 'POST', '/oa/file-favorite/create', params={'nodeId': nodes[name]})
            born = dt.datetime.fromisoformat(str(lib.one('SELECT create_time FROM oa_file_node WHERE id = %s', nodes[name])['create_time']))
            stamp('oa_file_favorite', {'node_id': nodes[name], 'user_id': user_id(who)}, min(born + dt.timedelta(hours=dice(who, name).uniform(1, 30)), NOW))
    flush()
    log(f'企业云盘：{len(D.DRIVE)} 个文件夹，{sum(len(row[4]) for row in D.DRIVE)} 个文件，回收站 {len(D.DRIVE_RECYCLED)} 个')


def run(ctx):
    leave = leave_plan()
    attendance(leave)
    clean_uploads()
    announcements(discussions())
    tasks()
    schedules()
    plans(leave)
    work_reports(leave)
    notes()
    contacts()
    drive()
