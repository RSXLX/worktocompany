"""OA 审批与资源：请假、加班、转正、离职、报销、用品、印章、车辆、出差、会议室、公文。

单据由申请人本人通过接口提交，审批人逐级处理，编号、库存、收文都由业务代码产生。接口只能产生“现在”的记录，
所以每张单据办完以后，再把流程、业务表的时间和单据编号一起改到过去。内容在 data/oa_approval.py。

重复执行：用品、印章、车辆、会议室、公文模板按编码或名称更新，编号不变；单据删掉重建，只删本脚本造的，
使用者自己提交的保留。

10_oa_daily 生成打卡和日报时，用到这里的 away、settled、span、trip_dates，以及 LEAVES、OVERTIMES、TRAVELS 三张表，
改名或改列的时候要一起改。
"""
import collections
import contextlib
import datetime as dt
import functools
import importlib.util
import math
import pathlib
import random
import re
import time

import lib
from lib import check, log, rows, user_id

_spec = importlib.util.spec_from_file_location('oa_approval_data', pathlib.Path(__file__).parent / 'data/oa_approval.py')
D = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(D)


def steady(call, *args, **more):
    """别的脚本同时在写库时偶尔会死锁，这时事务已经回滚，稍后再试。"""
    for wait in (1, 2, 4, 0):
        try:
            return call(*args, **more)
        except RuntimeError as error:  # 接口的死锁只返回 500，原因在后端日志里
            if not wait or not (getattr(error, 'code', None) == 500 or 'Deadlock' in str(error)):
                raise
            time.sleep(wait)


api = functools.partial(steady, lib.api)


@contextlib.contextmanager
def steady_sql():
    """本脚本和 lib.retime_process、lib.drop_process 的写语句都是固定值，死锁后整段重做不会出错。只在本脚本执行期间生效。"""
    plain, lib.sql = lib.sql, functools.partial(steady, lib.sql)
    try:
        yield
    finally:
        lib.sql = plain


NOW = dt.datetime.combine(lib.today(), dt.datetime.now().time().replace(microsecond=0))
ONLINE = lib.at(lib.next_workday(lib.day(-420)), '10:00')  # 系统启用、台账建立的时间，与流程定义一致

# ---------- 单据类型 ----------

# 名称，表，接口，提交方式，提交时编号放在哪里（body 请求体，id 查询参数），编号前缀，用来认出旧单据的字段
Kind = collections.namedtuple('Kind', 'name table path method carry prefix mark')
KINDS = {
    'leave': Kind('请假', 'oa_leave_apply', '/oa/leave-apply', 'POST', 'body', '', ('title', 'reason')),
    'overtime': Kind('加班', 'oa_overtime_apply', '/oa/overtime-apply', 'POST', 'body', '', ('title', 'reason')),
    'regular': Kind('转正', 'oa_regular_apply', '/oa/regular-apply', 'POST', 'body', '', ('title',)),
    'resign': Kind('离职', 'oa_resign_apply', '/oa/resign-apply', 'POST', 'body', '', ('title',)),
    'reimbursement': Kind('费用报销', 'oa_reimbursement', '/oa/reimbursement', 'POST', 'body', '', ('title', 'reason')),
    'supply': Kind('用品领用', 'oa_supply_apply', '/oa/supply-apply', 'PUT', 'id', 'YP', ('reason',)),
    'seal': Kind('用印', 'oa_seal_apply', '/oa/seal-apply', 'PUT', 'id', 'YY', ('documentTitle', 'reason')),
    'vehicle': Kind('用车', 'oa_vehicle_apply', '/oa/vehicle-apply', 'PUT', 'id', 'YC', ('reason',)),
    'return': Kind('还车', 'oa_vehicle_return', '/oa/vehicle-return', 'PUT', 'id', 'HC', ()),
    'travel': Kind('出差', 'oa_travel_apply', '/oa/travel-apply', 'POST', 'body', 'CC', ('reason',)),
    'claim': Kind('差旅报销', 'oa_travel_reimbursement', '/oa/travel-reimbursement', 'POST', 'body', 'CLBX', ()),
    'booking': Kind('会议室预定', 'oa_meeting_room_booking', '/oa/meeting-room-booking', 'PUT', 'id', 'HY',
                    ('title', 'description')),
    'send': Kind('发文', 'oa_official_doc_send', '/oa/officialdoc-send', 'POST', 'id', 'FW', ('title',)),
    'receive': Kind('收文', 'oa_official_doc_receive', '/oa/officialdoc-receive', 'POST', 'id', 'SW', ('title', 'documentNo')),
}

UNSENT, RUNNING, PASSED, REJECTED, CANCELED = -1, 1, 2, 3, 4  # 单据的审批状态

ids = {}  # 编号：{'用品': {编码: 编号}, '印章': {名称: 编号}, '车辆': {车牌: 编号}, '会议室': …, '公文模板': …, 'dept': …}
fixes = []  # 最后一起执行的 SQL
pictures = {}  # 台账图片：{'印章': {名称: 地址}, …}


class Doc:
    """一张单据：谁在什么时候提交了什么，每一步审批在什么时候办完。

    created、sent 是保存和提交的时间，times 是每个人工步骤的时间，last 是最近一次变动的时间。
    done 在审批走完以后调用，用来补业务状态和做后续操作。
    """

    def __init__(self, kind, user, created, body, steps, done=None, sent=None, number=None):
        self.kind, self.user, self.body, self.steps, self.done, self.id = kind, user, body, steps, done, number
        self.dice = random.Random(f'{kind} {user} {created}')  # 同样的单据每次得到同样的零头
        self.created = created + self.some_seconds()
        self.sent = sent or self.created + self.some_seconds(45, 240)
        self.process, self.times, self.waiting, self.copies = None, [], False, []
        moment = self.sent
        for step in steps or ():
            if step == D.WAIT:
                self.waiting = True
                break
            moment = lib.later(moment, step[0]) + self.some_seconds()
            self.times.append(moment)
        self.last = self.created if steps is None else moment
        check(self.last <= NOW, f'{self} 的时间在未来：{self.last}')

    def __str__(self):
        return f'{KINDS[self.kind].name}（{self.user} {self.created:%m-%d %H:%M}）'

    def some_seconds(self, low=0, high=60):
        return dt.timedelta(seconds=self.dice.randrange(low, high))

    @property
    def status(self):
        if self.steps is None:
            return UNSENT
        if self.waiting:
            return RUNNING
        return {D.YES: PASSED, D.NO: REJECTED, D.CANCEL: CANCELED}[self.steps[-1][1] if self.steps else D.YES]


def fix(table, number, **changes):
    """记下一处要改的字段，最后一起执行。"""
    pairs = ', '.join(f'`{name}` = {lib.quote(value)}' for name, value in changes.items())
    fixes.append(f'UPDATE {table} SET {pairs} WHERE id = {number}')


def at(spot):
    """（日，时刻）→ 时间。"""
    return lib.at(D.on(spot[0]), spot[1])


# ---------- 附件和图片 ----------

COMPANY = '示例科技有限公司'
RED = (200, 40, 45)


def pdf(drawn):
    """一页 A4 的 PDF，drawn 是绘图指令。中文用阅读器自带的宋体，不嵌入字体，文件只有几 KB。"""
    stream = '\n'.join(drawn).encode()
    objects = [
        b'<< /Type /Catalog /Pages 2 0 R >>',
        b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
        b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>',
        b'<< /Length %d >>\nstream\n%s\nendstream' % (len(stream), stream),
        b'<< /Type /Font /Subtype /Type0 /BaseFont /STSong-Light /Encoding /UniGB-UCS2-H /DescendantFonts [6 0 R] >>',
        b'<< /Type /Font /Subtype /CIDFontType0 /BaseFont /STSong-Light /DW 1000 /W [1 95 500] /FontDescriptor 7 0 R '
        b'/CIDSystemInfo << /Registry (Adobe) /Ordering (GB1) /Supplement 2 >> >>',
        b'<< /Type /FontDescriptor /FontName /STSong-Light /Flags 6 /FontBBox [-25 -254 1000 880] /ItalicAngle 0 '
        b'/Ascent 880 /Descent -120 /CapHeight 880 /StemV 93 >>',
    ]
    out, places = bytearray(b'%PDF-1.4\n'), []
    for index, value in enumerate(objects, 1):
        places.append(len(out))
        out += b'%d 0 obj\n%s\nendobj\n' % (index, value)
    start = len(out)
    out += b'xref\n0 %d\n0000000000 65535 f \n' % (len(objects) + 1)
    out += b''.join(b'%010d 00000 n \n' % place for place in places)
    out += b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objects) + 1, start)
    return bytes(out)


def ink(color, stroke=False):
    return ' '.join(f'{part / 255:.3f}' for part in color) + (' RG' if stroke else ' rg')


def put(x, y, size, value, color=(0, 0, 0), angle=0, bold=False):
    """在 (x, y) 写一行字；宋体没有粗体，bold 用描边加粗。"""
    turn = math.radians(angle)
    cos, sin = math.cos(turn), math.sin(turn)
    heavy = f'2 Tr {size / 40:.2f} w {ink(color, True)}' if bold else '0 Tr'
    return (f'BT {ink(color)} {heavy} /F1 {size} Tf {cos:.4f} {sin:.4f} {-sin:.4f} {cos:.4f} {x:.2f} {y:.2f} Tm '
            f'<{value.encode("utf-16-be").hex()}> Tj ET')


def width(value):
    """占几个汉字宽，字母和数字算半个。"""
    return sum(.5 if char < '\x7f' else 1 for char in value)


def wrap(value, limit):
    """按行宽折行，标点不放在行首。"""
    lines, line = [], ''
    for char in value:
        if width(line + char) > limit and char not in '，。、；：）”》':
            lines.append(line)
            line = ''
        line += char
    return lines + [line]


def receipt(title, lines):
    """报销票据的汇总页。"""
    return pdf([put(72, 764, 18, title), '72 748 m 523 748 l S', *(put(72, 720 - 22 * n, 11, line) for n, line in enumerate(lines))])


def letter(head, size, seal, double, number, title, texts, date):
    """盖好章的正式公文：红头、发文字号、标题、正文、落款。"""
    def middle(y, size, value, **more):
        return put(297.5 - size * width(value) / 2, y, size, value, **more)

    drawn = [middle(738, size, head, color=RED, bold=True), middle(694, 14, number), ink(RED, True)]
    drawn += ['2 w 72 680 m 523 680 l S', '0.6 w 72 676 m 523 676 l S'] if double else ['1.2 w 72 680 m 523 680 l S']
    y = 636
    for line in wrap(title, 21):
        drawn.append(middle(y, 20, line, bold=True))
        y -= 30
    y -= 8
    for text in texts:
        for line in wrap('\u3000\u3000' + text, 32):
            drawn.append(put(72, y, 14, line))
            y -= 25
    y -= 34
    for line in (head, f'{date.year} 年 {date.month} 月 {date.day} 日'):
        drawn.append(put(500 - 14 * width(line), y, 14, line))
        y -= 24
    # 印章盖在落款上，骑着单位名和日期
    chars, star = seal_shape(seal)
    x0, y0, scale = 500 - 14 * width(head) / 2, y + 36, .56
    bend = .5523
    drawn += [f'q {scale} 0 0 {scale} {x0:.1f} {y0:.1f} cm {ink(RED, True)} 6 w 92 0 m',
              *(f'{a * 92:.1f} {b * 92:.1f} {c * 92:.1f} {d * 92:.1f} {e * 92} {f * 92} c' for a, b, c, d, e, f in (
                  (1, bend, bend, 1, 0, 1), (-bend, 1, -1, bend, -1, 0), (-1, -bend, -bend, -1, 0, -1), (bend, -1, 1, -bend, 1, 0))),
              'S ' + ink(RED), ' '.join(f'{x:.1f} {-y:.1f} {"l" if n else "m"}' for n, (x, y) in enumerate(star)) + ' h f']
    for char, x, y, angle, size in chars:
        turn = math.radians(-angle)
        left, down = -size / 2, -size * .36  # 从字的中心移到左下角
        drawn.append(put(x + left * math.cos(turn) - down * math.sin(turn), -y + left * math.sin(turn) + down * math.cos(turn),
                         size, char, color=RED, angle=-angle))
    return pdf([*drawn, 'Q'])


def seal_shape(name):
    """圆章上的字和五角星：圆心是原点，外圈半径 92，y 向下。返回 [(字, x, y, 角度, 字号)] 和星的顶点。"""
    chars, middle = [], (len(COMPANY) - 1) / 2
    for index, char in enumerate(COMPANY):
        angle = (index - middle) * 31
        chars.append((char, 68 * math.sin(math.radians(angle)), -68 * math.cos(math.radians(angle)), angle, 25))
    face, _, tail = name.replace('示例科技', '').replace('公章', '').partition('（')  # 公章中间没有字
    size = min(19, 118 / max(len(face), 1))
    chars += [(char, (index - (len(face) - 1) / 2) * size, 50, 0, size) for index, char in enumerate(face)]
    chars += [(char, (index - (len(tail) + 1) / 2) * 9, 70, 0, 14) for index, char in enumerate(f'({tail[:-1]})')] if tail.rstrip('）').isdigit() else []
    star = [((12 if n % 2 else 31) * math.sin(math.pi * n / 5), -(12 if n % 2 else 31) * math.cos(math.pi * n / 5)) for n in range(10)]
    return chars, star


def svg(box, *shapes):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}">{"".join(shapes)}</svg>'


def tag(name, **more):
    """tag('rect', x=1, stroke_width=2) → <rect x="1" stroke-width="2"/>"""
    return f'<{name} ' + ' '.join(f'{key.rstrip("_").replace("_", "-")}="{value}"' for key, value in more.items()) + '/>'


def seal_picture(record):
    """印模。法人章是方章，其余是圆章。"""
    red, name = '#%02X%02X%02X' % RED, record['name']
    if record['type'] == D.LEGAL_SEAL:
        chars = [(char, x, y, 0, 72) for char, x, y in zip('陈屿之印', (38, 38, -38, -38), (-38, 38, -38, 38))]  # 从右往左读
        frame = [tag('rect', x=-84, y=-84, width=168, height=168, rx=6, fill='none', stroke=red, stroke_width=7)]
    else:
        chars, star = seal_shape(name)
        frame = [tag('circle', r=92, fill='none', stroke=red, stroke_width=6),
                 tag('polygon', points=' '.join(f'{x:.1f},{y:.1f}' for x, y in star), fill=red)]
    return svg('-100 -100 200 200', *frame, *(
        f'<text x="{x:.1f}" y="{y:.1f}" dy=".36em" text-anchor="middle" font-family="SimSun,Songti SC,STSong,serif" font-weight="bold" '
        f'font-size="{size:.0f}" fill="{red}" transform="rotate({angle:.0f} {x:.1f} {y:.1f})">{char}</text>'
        for char, x, y, angle, size in chars))


def vehicle_picture(record):
    """车辆侧面图：商务车车身长、货车带货箱。"""
    paint, glass, dark = D.PAINT[record['no']], '#C9D6E2', '#2F3640'
    body = {
        '轿车': [tag('path', d='M12 76 Q12 64 26 62 L38 60 Q50 44 66 44 H90 Q104 44 116 60 L136 64 Q148 66 148 78 V84 H12 Z', fill=paint),
               tag('path', d='M46 60 Q54 50 66 50 H77 V60 Z M82 50 H90 Q99 50 107 60 H82 Z', fill=glass)],
        '商务车': [tag('path', d='M10 84 V48 Q10 38 22 38 H98 Q108 38 118 52 L124 60 L140 64 Q150 67 150 78 V84 Z', fill=paint),
                tag('path', d='M18 45 H46 V58 H18 Z M51 45 H79 V58 H51 Z M84 45 H97 Q104 46 113 58 H84 Z', fill=glass)],
        '厢式货车': [tag('rect', x=8, y=30, width=96, height=52, rx=2, fill='#E4E7EB', stroke='#B9C0C8', stroke_width=1.5),
                 tag('path', d='M107 82 V44 H128 Q134 44 138 52 L144 62 Q151 64 151 70 V82 Z', fill=paint),
                 tag('path', d='M114 50 H127 Q131 50 134 56 L137 62 H114 Z', fill=glass), tag('rect', x=8, y=80, width=143, height=5, fill='#8B939C')],
    }[record['type']]
    wheels = [tag('circle', cx=x, cy=85, r=r, fill=color) for x in ((34, 124) if record['type'] == '厢式货车' else (40, 120))
              for r, color in ((11, dark), (5, '#A9B1BA'))]
    return svg('0 -16 160 160', tag('rect', y=-16, width=160, height=160, fill='#F2F4F6'),
               tag('ellipse', cx=80, cy=96, rx=72, ry=4, fill='#DDE1E5'), *body, *wheels)


def room_picture(record):
    """会议室平面图，座位数和台账一致。"""
    seats, kind = record['seatCount'], record['type']
    shapes = [tag('rect', width=140, height=100, fill='#F4F1EB'), tag('rect', x=3, y=3, width=134, height=94, fill='none', stroke='#9AA3AD', stroke_width=2)]

    def chair(x, y, size=7):
        return tag('rect', x=round(x - size / 2, 1), y=round(y - size / 2, 1), width=size, height=size, rx=round(size / 4, 1), fill='#5C7189')

    if kind in (D.TRAINING, D.HALL):  # 讲台在左，座位一排一排朝向讲台
        rows_, gap = (5, 14) if kind == D.TRAINING else (8, 10)
        columns = seats // rows_
        step = 98 / columns
        shapes += [tag('rect', x=9, y=24, width=4, height=52, fill='#39434E'), tag('rect', x=18, y=38, width=8, height=24, rx=1, fill='#C8A77E')]
        shapes += [chair(37 + step * column, 50 + gap * (row - (rows_ - 1) / 2), 6 if kind == D.TRAINING else 4.6)
                   for row in range(rows_) for column in range(columns)]
        return svg('0 0 140 100', *shapes)
    side = (seats - 2) // 2 if seats > 6 else seats // 2
    length = max(44, side * 12)
    left = 74 - length / 2
    shapes += [tag('rect', x=9, y=34, width=4, height=32, fill='#39434E'),
               tag('rect', x=left, y=38, width=length, height=24, rx=12 if kind == D.OUTER else 4, fill='#C8A77E')]
    shapes += [chair(left + length * (n + .5) / side, y) for n in range(side) for y in (31, 69)]
    shapes += [chair(left - 7, 50), chair(left + length + 7, 50)] if seats > 6 else []
    return svg('0 0 140 100', *shapes)


def keep(user, when, name, content):
    """上传一个文件并把上传时间改成 when。同名文件会互相覆盖，所以每次放进单独的目录。"""
    url = lib.upload(user, name, content, f'oa/{when:%Y%m%d%H%M}-{user}')
    fixes.append(f'UPDATE infra_file SET create_time = {lib.quote(when)}, update_time = {lib.quote(when)} '
                 f'WHERE url = {lib.quote(url)}')
    return url


def attach(user, when, title, lines):
    """报销票据，返回附件地址列表。"""
    person = lib.person(user)['name']
    return [keep(user, when, f'{title}票据.pdf', receipt(title, [f'经办人：{person}', f'日期：{when:%Y-%m-%d}', *lines]))]


# ---------- 台账 ----------

def seed_ledger(name, table, path, key, records, status=None, picture=None):
    """按编码或名称更新台账，没有就新建；status 是造单据期间用的状态，最后由 close_ledger 改回来。

    picture 画出台账图片，只在还没有图片时上传。
    """
    old = rows(f'SELECT * FROM {table} WHERE tenant_id = 1 AND deleted = 0 AND {key} IN %s', tuple(record[key] for record in records))
    known = {row[key]: row['id'] for row in old}
    pictures[name] = {row[key]: row['pic_url'] for row in old if row.get('pic_url')}
    fresh = 0
    for index, record in enumerate(records):
        body = {**record, 'sort': index + 1, 'status': record['status'] if status is None else status}
        if picture:
            if record[key] not in pictures[name]:
                pictures[name][record[key]] = keep('admin', ONLINE + dt.timedelta(minutes=4 * index), f'{record[key]}.svg', picture(record))
            body['picUrl'] = pictures[name][record[key]]
        if record[key] in known:
            api('admin', 'PUT', path + '/update', {**body, 'id': known[record[key]]})
            continue
        known[record[key]] = number = api('admin', 'POST', path + '/create', body)
        created = ONLINE + dt.timedelta(minutes=4 * index)
        lib.backdate(table, number, created)
        fresh += 1
    ids[name] = known
    log(f'{len(records)} 项{name}，新建 {fresh} 项')


def close_ledger(name, path, key, records, busy):
    """把造单据期间放开的状态改回台账里写的状态。"""
    for index, record in enumerate(records):
        if record['status'] != busy:
            api('admin', 'PUT', path + '/update', {**record, 'sort': index + 1, 'id': ids[name][record[key]]})


def items():
    """用品：库存先加上这次要发出去的数量，全部发放、归还之后正好是台账里写的现存数。"""
    used = collections.Counter()
    for *_, lines, _, out in D.SUPPLY_APPLIES:
        if out:
            _, _, amounts, returns = (*out, {}, [])[:4]
            for code, count in lines:
                used[code] += amounts.get(code, count)
            for code, count, *_ in returns:
                used[code] -= count
    return [{
        'deptId': ids['dept']['财务部' if code in D.FINANCE_ITEMS else '人事行政部'], 'name': name, 'no': code,
        'category': category, 'manageType': manage, 'model': model, 'unit': unit, 'referencePrice': price,
        'stockQuantity': stock + used[code], 'minStockQuantity': least, 'remark': remark,
        'status': 1 if code in D.STOPPED_ITEMS else 0,
    } for code, name, category, manage, model, unit, price, stock, least, remark in D.ITEMS]


def seals():
    return [{
        'deptId': ids['dept'][dept], 'name': name, 'type': type_, 'category': category, 'keeperUserId': user_id(keeper),
        'keeperDeptId': lib.person(keeper)['dept_id'], 'status': status, 'remark': remark,
        'purchaseTime': ONLINE - dt.timedelta(days=1080 if status == D.STOPPED else 21),
        'enableTime': ONLINE - dt.timedelta(days=1070 if status == D.STOPPED else 0),
        'disableTime': ONLINE if status == D.STOPPED else None,
    } for _, name, type_, category, dept, keeper, status, remark in D.SEALS]


def vehicles():
    def due(days):
        return lib.at(lib.day(days), '00:00')

    return [{
        'no': plate, 'name': name, 'deptId': ids['dept']['人事行政部'], 'type': type_, 'category': category, 'brandModel': model,
        'seatCount': seats, 'barePrice': price, 'compulsoryInsuranceExpireTime': due(must), 'commercialInsuranceExpireTime': due(more),
        'inspectionExpireTime': due(check_), 'status': status, 'remark': remark,
    } for plate, name, type_, category, model, seats, price, (must, more, check_), status, remark in D.VEHICLES]


def rooms():
    return [{
        'name': name, 'location': place, 'type': type_, 'managerUserId': user_id(manager), 'status': status, 'seatCount': seats,
        'equipments': tools, 'allowBooking': True, 'needApproval': approval, 'bookingScope': 0, 'bookingUserIds': [],
        'remark': remark, 'fileUrls': [],
    } for name, place, type_, manager, seats, tools, approval, status, remark in D.ROOMS]


def templates():
    return [{
        'name': name, 'authorityName': head, 'fontSize': size, 'noPrefix': prefix, 'separatorType': int(double),
        'sealPicUrl': pictures['印章'][seal], 'status': int(stopped), 'remark': remark,
    } for _, name, head, size, prefix, seal, double, stopped, remark in D.TEMPLATES]


def seed_ledgers():
    ids['dept'] = {row['name']: row['id'] for row in rows('SELECT id, name FROM system_dept WHERE tenant_id = 1 AND deleted = 0')}
    seed_ledger('用品', 'oa_supply_item', '/oa/supply-item', 'no', items())
    seed_ledger('印章', 'oa_seal', '/oa/seal', 'name', seals(), status=D.IN_STOCK, picture=seal_picture)
    seed_ledger('车辆', 'oa_vehicle', '/oa/vehicle', 'no', vehicles(), status=D.IDLE, picture=vehicle_picture)
    seed_ledger('会议室', 'oa_meeting_room', '/oa/meeting-room', 'name', rooms(), status=0, picture=room_picture)
    seed_ledger('公文模板', 'oa_official_doc_template', '/oa/officialdoc-template', 'name', templates())
    # 更新接口不改库存；印章编号里带日期
    for record in items():
        fixes.append(f'UPDATE oa_supply_item SET stock_quantity = {record["stockQuantity"]} WHERE id = {ids["用品"][record["no"]]}')
    for index, record in enumerate(seals(), 1):
        fix('oa_seal', ids['印章'][record['name']], no=f'YZ{ONLINE:%Y%m%d}{index:06d}')
    flush()


def close_ledgers():
    close_ledger('印章', '/oa/seal', 'name', seals(), D.IN_STOCK)
    close_ledger('车辆', '/oa/vehicle', 'no', vehicles(), D.IDLE)
    close_ledger('会议室', '/oa/meeting-room', 'name', rooms(), 0)


# ---------- 人事类单据 ----------

def away():
    """{用户名: {不在公司的日期}}：已经通过的整天请假和出差。"""
    found = collections.defaultdict(set)
    for user, _, _, type_, begin, length, _, _, steps in D.LEAVES:
        if isinstance(length, int) and settled(steps):
            found[user] |= span(*leave_dates(type_, begin, length))
    for _, user, _, _, begin, length, *_, steps in D.TRAVELS:
        if settled(steps):
            found[user] |= span(*trip_dates(begin, length))
    return found


def settled(steps):
    return steps is not None and all(step != D.WAIT and step[1] == D.YES for step in steps)


def span(first, last):
    return {first + dt.timedelta(days=n) for n in range((last - first).days + 1)}


def leave_dates(type_, begin, length):
    if type_ == D.MARRIAGE:  # 按自然日
        first = D.monday(begin)
        return first, first + dt.timedelta(days=length - 1)
    return D.block(begin, length)


def trip_dates(begin, length):
    if isinstance(begin, dt.date):
        return begin, begin + dt.timedelta(days=length - 1)
    return D.block(begin, length)


def marked(type_):
    """请假、出差通过后，后端在考勤表写一条记录，写入时间改成审批时间。"""
    def done(doc):
        if doc.status == PASSED:
            fixes.append(f'UPDATE oa_attendance SET create_time = {lib.quote(doc.last)}, update_time = {lib.quote(doc.last)} '
                         f'WHERE user_id = {user_id(doc.user)} AND type = {type_} '
                         f'AND attendance_time = {lib.quote(doc.body["startTime"])}')
    return done


def leaves():
    for user, day, clock, type_, begin, length, title, reason, steps in D.LEAVES:
        if isinstance(length, int):
            first, last = leave_dates(type_, begin, length)
            start, end = lib.at(first, '09:00'), lib.at(last, '18:00')
        else:
            hours = {'上午': ('09:00', '12:00'), '下午': ('13:30', '18:00')}[length]
            start, end = (lib.at(D.on(begin), hour) for hour in hours)
        name = D.LEAVE_NAMES[type_]
        yield Doc('leave', user, at((day, clock)), {
            'title': title if name in title else f'{name}：{title}', 'type': type_, 'startTime': start, 'endTime': end,
            'urgency': 2 if type_ == D.SICK else 1, 'reason': reason, 'fileUrls': [],
        }, steps, marked(3))


def overtimes():
    for user, day, clock, type_, date, start, end, title, reason, steps in D.OVERTIMES:
        begin, finish = lib.at(D.on(date), start), lib.at(D.on(date), end)
        yield Doc('overtime', user, at((day, clock)), {
            'title': title, 'type': type_, 'startTime': begin, 'endTime': finish + dt.timedelta(days=finish < begin),
            'urgency': 2 if D.on(day) == D.on(date) else 1, 'reason': reason,
        }, steps)


def regulars():
    names = ('experience', 'understanding', 'growth', 'deficiency', 'improvement', 'suggestion')
    for user, date, clock, title, begin, end, *texts, steps in D.regulars():
        yield Doc('regular', user, at((date, clock)), {
            'title': title, 'urgency': 1, 'startTime': lib.at(begin, '00:00'), 'endTime': lib.at(end, '00:00'),
            **dict(zip(names, texts)),
        }, steps)


def resigns():
    for user, day, clock, title, successor, unfinished, reason, unpaid, steps in D.RESIGNS:
        yield Doc('resign', user, at((day, clock)), {
            'title': title, 'urgency': 2, 'handoverUserId': user_id(successor), 'unfinishedWork': unfinished,
            'reason': reason, 'hasPendingReimbursement': unpaid,
        }, steps)


# ---------- 费用类单据 ----------

def money(value):
    return f'{value:,.2f} 元'


def reimbursements():
    for user, day, clock, title, customer, witness, reason, lines, steps in D.REIMBURSEMENTS:
        created = at((day, clock))

        def body(user=user, created=created, title=title, customer=customer, witness=witness, reason=reason, lines=lines, steps=steps):
            total = sum(price for *_, price in lines)
            papers = [f'{lib.at(D.on(date), "12:00"):%m-%d}  {text}  {money(price)}' for date, _, text, _, price in lines]
            return {
                'title': title, 'urgency': 1, 'witnessUserId': user_id(witness), 'customerName': customer, 'reason': reason,
                'paymentMethod': D.CASH if title in D.CASH_REIMBURSEMENTS else D.CARD,
                'fileUrls': attach(user, created, title, [*papers, f'合计：{money(total)}']) if steps is not None else [],
                'items': [{'expenseTime': lib.at(D.on(date), '12:00'), 'expenseType': type_, 'description': text,
                           'invoiceCount': count, 'price': price} for date, type_, text, count, price in lines],
            }
        yield Doc('reimbursement', user, created, Later(body, title=title, reason=reason), steps)


class Later(dict):
    """提交时才算出完整内容的请求体；先给出用来认出旧单据的字段。"""

    def __init__(self, make, **known):
        super().__init__(known)
        self.make = make


def travels(trips):
    for code, user, day, clock, begin, length, city, transport, reason, companion, price, remark, steps in D.TRAVELS:
        first, last = trip_dates(begin, length)
        go, back = lib.at(first, '08:30'), lib.at(last, '17:00')
        (home, _), (there, hours) = D.CITIES[D.HOME_CITY], D.CITIES[city]
        ride = dt.timedelta(hours=hours)
        trips[code] = doc = Doc('travel', user, at((day, clock)), {
            'reason': reason, 'startTime': go, 'endTime': back + ride, 'companion': companion, 'estimatedPrice': price,
            'remark': remark, 'fileUrls': [], 'items': [
                {'departureAreaId': home, 'arrivalAreaId': there, 'startTime': go, 'endTime': go + ride,
                 'transportType': transport, 'remark': '去程'},
                {'departureAreaId': there, 'arrivalAreaId': home, 'startTime': back, 'endTime': back + ride,
                 'transportType': transport, 'remark': '返程'}],
        }, steps, marked(4))
        doc.city, doc.first, doc.nights = city, first, length - 1
        yield doc


def claims(trips):
    """差旅报销：关联已经通过的出差申请。"""
    for code, day, clock, go, back, room, taxi, meal, remark, steps, paid in D.TRAVEL_REIMBURSEMENTS:
        trip, created = trips[code], at((day, clock))
        user, city, nights = trip.user, trip.city, trip.nights
        last = trip.first + dt.timedelta(days=nights)
        lines = [(D.FARE, trip.first, D.HOME_CITY, city, go, '去程票'), (D.FARE, last, city, D.HOME_CITY, back, '返程票'),
                 (D.LODGING, trip.first, city, city, room * nights, f'住宿 {nights} 晚'), (D.CITY, last, city, city, taxi, '市内交通'),
                 (D.MEAL, last, city, city, meal, '餐费')]
        lines = [line for line in lines if line[4]]

        def body(trip=trip, created=created, lines=lines, remark=remark):
            papers = [f'{date:%m-%d}  {text}  {money(price)}' for _, date, _, _, price, text in lines]
            total = sum(line[4] for line in lines)
            return {
                'reason': trip.body['reason'], 'startTime': trip.body['startTime'], 'endTime': trip.body['endTime'],
                'travelApplyId': trip.id, 'remark': remark,
                'fileUrls': attach(trip.user, created, f'{trip.city}出差', [*papers, f'合计：{money(total)}']),
                'items': [{'expenseType': type_, 'expenseTime': lib.at(date, '12:00'), 'departureCity': start, 'arrivalCity': end,
                           'price': price, 'description': text} for type_, date, start, end, price, text in lines],
            }

        def done(doc, paid=paid):
            if paid:  # 付款没有接口
                fix('oa_travel_reimbursement', doc.id, pay_status=1, update_time=lib.later(doc.last, 960))
        yield Doc('claim', user, created, Later(body, reason=trip.body['reason']), steps, done)


# ---------- 用品、印章、车辆 ----------

def supplies():
    borrowed = {code for code, _, _, manage, *_ in D.ITEMS if manage == D.BORROW}
    for user, day, clock, reason, lines, steps, out in D.SUPPLY_APPLIES:
        yield Doc('supply', user, at((day, clock)), {
            'applyTime': lib.at(D.on(day), '00:00'), 'useType': 2 if borrowed.issuperset(code for code, _ in lines) else 1,
            'pickupMethod': 1, 'reason': reason, 'remark': '', 'fileUrls': [],
            'items': [{'itemId': ids['用品'][code], 'applyQuantity': count} for code, count in lines],
        }, steps, lambda doc, out=out: hand_out(doc, out))


def hand_out(doc, out):
    """发放和归还，由前台办理。"""
    lines = {row['item_id']: row for row in rows(
        'SELECT id, item_id, apply_quantity AS count FROM oa_supply_apply_item WHERE apply_id = %s', doc.id)}
    changed = {row['id']: {'create_time': doc.created, 'update_time': doc.last} for row in lines.values()}
    if out:
        check(doc.status == PASSED, f'{doc} 没有通过，不能发放')
        minutes, remark, amounts, returns = (*out, {}, [])[:4]
        clerk = 'zhaoheng' if doc.user != 'zhaoheng' else 'admin'
        moment = lib.later(doc.last, minutes) + doc.some_seconds()
        check(moment <= NOW, f'{doc} 的发放时间在未来')
        codes = {number: code for code, number in ids['用品'].items()}
        for item, row in lines.items():
            api(clerk, 'PUT', '/oa/supply-issue/issue', {
                'id': row['id'], 'issuedQuantity': amounts.get(codes[item], row['count']), 'issueRemark': remark})
            changed[row['id']].update(issue_time=moment, update_time=moment)
        for code, count, day, remark in returns:
            back = at((day, '17:20')) + doc.some_seconds(0, 1500)
            check(moment < back <= NOW, f'{doc} 的归还时间不对')
            row = lines[ids['用品'][code]]
            api(clerk, 'PUT', '/oa/supply-issue/return', {'id': row['id'], 'quantity': count, 'returnRemark': remark})
            changed[row['id']]['update_time'] = back
    for number, values in changed.items():
        fix('oa_supply_apply_item', number, **values)


def seal_applies():
    names = {code: name for code, name, *_ in D.SEALS}
    for user, day, clock, seal, type_, mode, title, paper, count, reason, use, steps, more in D.SEAL_APPLIES:
        yield Doc('seal', user, at((day, clock)), {
            'sealId': ids['印章'][names[seal]], 'type': type_, 'mode': mode, 'documentTitle': title, 'documentType': paper,
            'documentCount': count, 'reason': reason, 'expectedUseTime': at(use),
            'expectedReturnTime': at(more['back']) if 'back' in more else None, 'contractPrice': more.get('price'),
            'contractParty': more.get('party', ''), 'urgent': bool(more.get('urgent')), 'remark': more.get('remark', ''), 'fileUrls': [],
        }, steps, lambda doc, more=more: stamp(doc, more))


def stamp(doc, more):
    """用印登记没有接口：现场用印记使用时间，外借记借出和归还时间。"""
    if doc.status != PASSED:
        return
    used = max(doc.body['expectedUseTime'], lib.later(doc.last, 10)) + doc.some_seconds(0, 900)
    if used > NOW:
        return  # 还没有到用印时间，保持待处理
    changes = {'actual_use_time': used, 'update_time': used, 'use_status': 1}
    if doc.body['mode'] == D.TAKE_OUT:
        changes['use_status'] = 2 if doc.body['expectedReturnTime'] > NOW else 4
        if 'returned' in more:
            back = at(more['returned'])
            changes.update(use_status=3, actual_return_time=back, update_time=back)
    fix('oa_seal_apply', doc.id, **changes)


def vehicle_applies():
    for user, day, clock, plate, start, end, origin, target, reason, passenger, steps, returns in D.VEHICLE_APPLIES:
        begin, finish = at(start), at(end)
        doc = Doc('vehicle', user, at((day, clock)), {
            'vehicleId': ids['车辆'][plate], 'startTime': begin, 'endTime': finish, 'startLocation': origin, 'endLocation': target,
            'reason': reason, 'passenger': passenger, 'remark': '',
        }, steps)
        yield doc
        for minutes, clock_, remark, steps_ in returns or ():
            back = lib.at(finish.date(), clock_)
            yield Doc('return', user, lib.later(back, minutes), Later(
                lambda doc=doc, begin=begin, back=back, origin=origin, target=target, reason=reason, passenger=passenger, remark=remark: {
                    'applyId': doc.id, 'actualStartTime': begin + dt.timedelta(minutes=8), 'startLocation': origin, 'reason': reason,
                    'passenger': passenger, 'actualReturnTime': back, 'returnLocation': target, 'remark': remark}), steps_)


# ---------- 会议室 ----------

REMINDERS = {0: 1, 5: 2, 10: 3, 15: 4, 30: 5}
YEAR = dt.timedelta(days=364)  # 整 52 周


def bookings():
    """预定。接口不接受已经开始的会议，所以先按 52 周以后提交，再把时间改回来。"""
    out = away()
    for user, weeks, weekday, start, end, room, title, host, guests, remind, text, steps in D.BOOKINGS:
        for number in weeks:
            date = lib.week(number)[weekday]
            if not lib.is_workday(date):
                continue
            begin, finish = lib.at(date, start), lib.at(date, end)
            dice = random.Random(f'{user} {title} {date}')
            # 提前一到三个工作日预定，避开预定人不在公司的日子
            last = min(date, lib.next_workday(D.ANCHOR, 1))
            days = -dice.randrange(1, 4)
            while lib.next_workday(last, days) in out[user]:
                days -= 1
            created = lib.at(lib.next_workday(last, days), '09:20') + dt.timedelta(minutes=dice.randrange(0, 450))
            shift = YEAR if begin <= NOW + dt.timedelta(minutes=30) else dt.timedelta()
            people = [user_id(name) for name in dict.fromkeys([host, *guests.split()])]
            yield Doc('booking', user, created, {
                'roomId': ids['会议室'][room], 'title': title, 'startTime': begin + shift, 'endTime': finish + shift,
                'moderatorUserId': user_id(host), 'attendeeUserIds': people, 'reminderType': REMINDERS[remind],
                'description': text, 'remark': '', 'fileUrls': [],
            }, [] if steps == D.CANCELLED else steps, lambda doc, begin=begin, finish=finish, off=steps == D.CANCELLED:
                hold(doc, begin, finish, off))


def hold(doc, begin, finish, off):
    changes = {'start_time': begin, 'end_time': finish}
    if off:
        api(doc.user, 'PUT', '/oa/meeting-room-booking/cancel', params={'id': doc.id})
        changes['update_time'] = min(lib.later(doc.last, 170), begin - dt.timedelta(hours=1), NOW)
    elif doc.status == PASSED and begin <= NOW:
        changes.update(use_status=2, update_time=finish) if finish <= NOW else changes.update(use_status=1, update_time=begin)
    fix('oa_meeting_room_booking', doc.id, **changes)


# ---------- 公文 ----------

def sends():
    styles = {code: (name, *style) for code, name, *style, _, _ in D.TEMPLATES}
    count = collections.Counter({'示科行': 27, '示科人': 8, '示科财': 6, '示科纪': 11, '示科函': 3})  # 之前已经发过的
    for code, user, day, clock, template, title, main, copy, urgency, texts, remark, steps in D.SENDS:
        name, head, size, prefix, seal, double = styles[template]
        date, created = D.on(day), at((day, clock))
        count[prefix] += 1
        body = {
            'templateId': ids['公文模板'][name], 'title': title, 'noPrefix': prefix, 'year': date.year, 'sequence': count[prefix],
            'secrecyLevel': D.INTERNAL, 'urgencyLevel': urgency, 'disclosureType': 2, 'issueTime': lib.at(date, '00:00'),
            'sendDeptId': lib.person(user)['dept_id'], 'mainDeptIds': [ids['dept'][dept] for dept in main],
            'copyDeptIds': [ids['dept'][dept] for dept in copy], 'content': ''.join(f'<p>{text}</p>' for text in texts),
            'remark': remark, 'fileUrls': [],
        }

        def make(body=body, user=user, created=created, head=head, size=size, seal=seal, double=double, texts=texts, date=date):
            number = f'{body["noPrefix"]}〔{body["year"]}〕{body["sequence"]}号'
            formal = letter(head, size, seal, double, number, body['title'], texts, date)
            return {**body, 'formalFileUrl': keep(user, created, f'{body["title"]}.pdf', formal)}
        # 草稿还没有正式公文
        yield Doc('send', user, created, body if steps is None else Later(make, title=title), steps,
                  lambda doc, code=code: deliver(doc, code))


def deliver(doc, code):
    """发文通过后各部门签收，其中一部分写了办理结果并办结。"""
    if doc.status != PASSED:
        return
    fix('oa_official_doc_send', doc.id, signer_user_id=user_id('chenyu'))
    names = {number: name for name, number in ids['dept'].items()}
    heads = {row['name']: row['username'] for row in rows('''
        SELECT d.name, u.username FROM system_dept d JOIN system_users u ON u.id = d.leader_user_id
        WHERE d.tenant_id = 1 AND d.deleted = 0''')}
    handled = {(where, dept): (user, result) for where, dept, user, result in D.HANDLED}
    out = away()
    for row in rows('SELECT * FROM oa_official_doc_receive WHERE send_id = %s ORDER BY id', doc.id):
        dept = names[row['receive_dept_id']]
        fix('oa_official_doc_receive', row['id'], create_time=doc.last, update_time=doc.last)
        handler, result = handled.get((code, dept), (None, None))
        # 只有部门负责人和人事行政部的同事有收文权限，具体办理的人记为主办人
        user = (handler or 'zhaoheng') if dept == '人事行政部' else heads[dept]
        handler = handler or user
        moment = lib.later(doc.last, doc.dice.randrange(15, 400)) + doc.some_seconds()
        while moment.date() in out[user]:
            moment = lib.at(lib.next_workday(moment.date()), '09:12') + doc.some_seconds(0, 1800)
        if dept in D.NOT_CLAIMED.get(code, ()) or moment > NOW:
            continue
        api(user, 'PUT', '/oa/officialdoc-receive/claim', params={'id': row['id']})
        claimed = {'receive_time': moment, 'handler_user_id': user_id(handler), 'update_time': moment}
        if result:
            sent = lib.later(moment, doc.dice.randrange(500, 1300)) + doc.some_seconds()
            boss = 'chenyu' if user in heads.values() else heads[dept]
            handling = Doc('receive', user, doc.last, None, [(doc.dice.randrange(30, 200), D.YES, '已阅，同意办结。')],
                           sent=sent, number=row['id'])
            api(user, 'PUT', '/oa/officialdoc-receive/update', {
                'id': row['id'], 'title': row['title'], 'documentNo': row['document_no'], 'secrecyLevel': row['secrecy_level'],
                'urgencyLevel': row['urgency_level'], 'receiveType': 0, 'receiveTime': moment, 'receiveDeptId': row['receive_dept_id'],
                'handlerUserId': user_id(handler), 'instruction': f'请{dept}按通知落实。', 'result': result, 'summary': '', 'remark': ''})
            submit(handling)
            check(handling.approvers == [boss], f'{handling} 应该由 {boss} 审批，实际是 {handling.approvers}')
            handled_docs.append(handling)
            claimed['update_time'] = handling.last
        fix('oa_official_doc_receive', row['id'], **claimed)


handled_docs = []


def receives():
    """外来公文，由人事行政部登记。"""
    for user, day, clock, title, number, urgency, handler, deadline, summary, instruction, result, steps in D.RECEIVES:
        created = at((day, clock))
        yield Doc('receive', user, created, {
            'title': title, 'documentNo': number.format(year=created.year), 'secrecyLevel': D.OPEN, 'urgencyLevel': urgency,
            'receiveType': 0, 'receiveTime': created - dt.timedelta(minutes=25), 'receiveDeptId': ids['dept']['人事行政部'],
            'handlerUserId': user_id(handler), 'instruction': instruction, 'result': result, 'summary': summary, 'remark': '',
            'deadlineTime': lib.at(D.on(deadline), '18:00'), 'fileUrls': [],
        }, steps)


# ---------- 提交与审批 ----------

def submit(doc):
    """保存、提交、逐级审批，再把流程的时间改到过去。"""
    kind = KINDS[doc.kind]
    if isinstance(doc.body, Later):
        doc.body.update(doc.body.make())
    if doc.id is None:
        doc.id = api(doc.user, 'POST', kind.path + '/create', doc.body)
    doc.approvers = []
    if doc.steps is not None:
        where = {'data': {'id': doc.id}} if kind.carry == 'body' else {'params': {'id': doc.id}}
        api(doc.user, kind.method, kind.path + '/submit', **where)
        doc.process = lib.one(f'SELECT process_instance_id AS p FROM {kind.table} WHERE id = %s', doc.id)['p']
        for _, action, reason in doc.steps[:len(doc.times)]:
            task = pending(doc)
            check(task, f'{doc} 已经没有待办，审批步骤写多了')
            pass_on(doc, task)
            if action == D.CANCEL:
                api(doc.user, 'DELETE', '/bpm/process-instance/cancel-by-start-user', data={'id': doc.process, 'reason': reason}, params={})
            else:
                decide(task, 'approve' if action == D.YES else 'reject', reason)
                doc.approvers.append(task['username'])
        check(not doc.copies, f'{doc} 的抄送没有用上：{doc.copies}')
        if doc.process:
            check(bool(pending(doc)) == doc.waiting, f'{doc} 的审批步骤和流程对不上')
            lib.retime_process(doc.process, doc.sent, *doc.times)
    fix(kind.table, doc.id, create_time=doc.created, update_time=doc.last)
    if doc.done:
        doc.done(doc)


def decide(task, verb, reason):
    api(task['username'], 'PUT', f'/bpm/task/{verb}', {'id': task['id'], 'reason': reason})


def pending(doc):
    """流程等着谁处理，没有时返回 None。

    发起人节点和前面已经审批过的人，由后端在提交以后自动通过。这一步遇到死锁时，后端只记一行日志，流程停在那里，
    所以在这里补上，意见和自动通过的一样。
    """
    while True:
        task = next(iter(lib.tasks(doc.process)), None)
        if not task or task['username'] not in (doc.user, *doc.approvers):
            return task
        log(f'{doc} 停在“{task["name"]}”，补一次自动通过')
        decide(task, 'approve', '发起人节点首次自动通过' if task['name'] == '发起人' else '仅审批一次，后续重复的审批节点均自动通过')


def assign_copies(docs):
    """按类型和标题、事由里的字，把审批时的抄送分到单据上，每条恰好对应一张。"""
    for boss, kind, words, names, text in D.COPIES:
        found = [doc for doc in docs if doc.kind == kind and doc.steps
                 and any(words in str(doc.body.get(key)) for key in ('title', 'documentTitle', 'reason'))]
        check(len(found) == 1, f'抄送“{words}”对应 {len(found)} 张{KINDS[kind].name}单据')
        found[0].copies.append((boss, names.split(), text))


def pass_on(doc, task):
    """审批人处理之前，先把单据抄送给相关的人。"""
    for copy in [copy for copy in doc.copies if copy[0] == task['username']]:
        boss, names, text = copy
        api(boss, 'PUT', '/bpm/task/copy', {'id': task['id'], 'copyUserIds': [user_id(name) for name in names], 'reason': text})
        doc.copies.remove(copy)


def flush():
    if fixes:
        lib.sql(';\n'.join(fixes))
        fixes.clear()


# ---------- 清理、编号、核对 ----------

def column(name):
    return re.sub('[A-Z]', lambda found: '_' + found.group().lower(), name)


def clean(docs):
    """删掉上次造的单据：按申请人和标题、事由认出来，关联的还车、差旅报销、收文、考勤和附件一起删。"""
    old, processes = {}, []

    def pick(kind, where, *values):
        found = rows(f'SELECT * FROM {KINDS[kind].table} WHERE {where}', *values) if all(values) else []
        old[kind] = old.get(kind, []) + found
        processes.extend(row['process_instance_id'] for row in found)

    def numbers(kind):
        return tuple(row['id'] for row in old[kind])

    for name, kind in KINDS.items():
        if kind.mark:
            mine = {(str(user_id(doc.user)), *(doc.body[key] for key in kind.mark)) for doc in docs if doc.kind == name}
            pick(name, f'(creator, {", ".join(map(column, kind.mark))}) IN %s', tuple(sorted(mine)))
    pick('return', 'apply_id IN %s', numbers('vehicle'))
    pick('claim', 'travel_apply_id IN %s', numbers('travel'))
    pick('receive', 'send_id IN %s', numbers('send'))

    lib.drop_process(*processes)
    for kind, type_ in (('leave', 3), ('travel', 4)):
        for row in old[kind]:
            fixes.append(f'DELETE FROM oa_attendance WHERE user_id = {row["creator"]} AND type = {type_} '
                         f'AND attendance_time = {lib.quote(row["start_time"])}')
    urls = {url for found in old.values() for row in found
            for url in re.findall(r'https?://[^",\]\s]+', f'{row.get("file_urls")} {row.get("formal_file_url")}')}
    for url in urls:
        fixes.append(f'DELETE c FROM infra_file_content c JOIN infra_file f ON f.config_id = c.config_id AND f.path = c.path '
                     f'WHERE f.url = {lib.quote(url)}')
        fixes.append(f'DELETE FROM infra_file WHERE url = {lib.quote(url)}')
    if old['supply']:
        fixes.append(f'DELETE FROM oa_supply_apply_item WHERE apply_id IN {lib.quote(numbers("supply"))}')
    for kind in old:
        if old[kind]:
            fixes.append(f'DELETE FROM {KINDS[kind].table} WHERE id IN {lib.quote(numbers(kind))}')
    flush()
    log(f'清理上次的单据 {sum(map(len, old.values()))} 张')


def renumber(docs):
    """单据编号里带日期，改成提交那天的；同一天从 1 往后排，避开已经用掉的号。"""
    for name, kind in KINDS.items():
        if not kind.prefix:
            continue
        mine = {doc.id for doc in docs if doc.kind == name}
        if name == 'receive':
            mine |= {row['id'] for row in rows('SELECT id FROM oa_official_doc_receive WHERE send_id IN %s',
                                               tuple(doc.id for doc in docs if doc.kind == 'send'))}
        table = rows(f'SELECT id, no, DATE_FORMAT(create_time, %s) AS day FROM {kind.table} ORDER BY create_time, id', '%Y%m%d')
        taken = {row['no'] for row in table if row['id'] not in mine}
        serial = collections.Counter()
        for row in table:
            if row['id'] in mine:
                while True:
                    serial[row['day']] += 1
                    number = f'{kind.prefix}{row["day"]}{serial[row["day"]]:06d}'
                    if number not in taken:
                        break
                fix(kind.table, row['id'], no=number)
    flush()


def verify(docs):
    """核对状态、库存和待办数量。"""
    for name, kind in KINDS.items():
        wanted = {doc.id: doc.status for doc in docs if doc.kind == name}
        actual = {row['id']: row['status'] for row in rows(f'SELECT id, status FROM {kind.table} WHERE id IN %s', tuple(wanted))}
        check(wanted == actual, f'{kind.name}的状态不对：{ {k: (v, actual.get(k)) for k, v in wanted.items() if actual.get(k) != v} }')
        log(f'{kind.name} {len(wanted)} 张：' + '，'.join(f'{text} {count}' for value, text in (
            (UNSENT, '草稿'), (RUNNING, '审批中'), (PASSED, '通过'), (REJECTED, '驳回'), (CANCELED, '撤销'))
            for count in [list(wanted.values()).count(value)] if count))
    stock = {row['no']: row['stock_quantity'] for row in rows('SELECT no, stock_quantity FROM oa_supply_item WHERE deleted = 0')}
    for code, *_, left, _, _ in D.ITEMS:
        check(stock[code] == left, f'{code} 的库存应该是 {left}，实际是 {stock[code]}')
    todo = rows('''SELECT u.nickname AS name, COUNT(*) AS n FROM ACT_RU_TASK t JOIN system_users u ON u.id = t.ASSIGNEE_
                   GROUP BY u.id, u.nickname ORDER BY u.id''')
    log('全部待办：' + '，'.join(f'{row["name"]} {row["n"]}' for row in todo))


# ---------- 入口 ----------

def plan():
    """全部单据，按提交时间排好。列表按编号倒序显示，所以要从早到晚依次创建。"""
    trips = {}
    docs = [*leaves(), *overtimes(), *regulars(), *resigns(), *reimbursements(), *supplies(), *seal_applies(), *vehicle_applies(),
            *travels(trips), *claims(trips), *bookings(), *sends(), *receives()]
    return sorted(docs, key=lambda doc: doc.created)


def run(ctx):
    with steady_sql():
        seed_ledgers()
        docs = plan()
        assign_copies(docs)
        clean(docs)
        log(f'提交 {len(docs)} 张单据')
        for index, doc in enumerate(docs, 1):
            submit(doc)
            if index % 60 == 0:
                log(f'已提交 {index} 张，到 {doc.created:%m-%d}')
        docs += handled_docs
        close_ledgers()
        flush()
        renumber(docs)
        verify(docs)
