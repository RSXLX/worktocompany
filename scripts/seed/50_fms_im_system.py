"""财务账套、即时通讯和系统消息：账套与凭证、聊天与频道、公告、站内信、操作日志和登录日志。

财务：从启用月份起逐月记账。上上个月及以前已结账，上个月是当前会计期间，结转凭证已生成，还有几张待审核；
这个月只记到今天。报表和账簿都由后端按凭证计算，脚本不直接写报表。

可以重复执行：每次先清掉自己上次写的数据（账套按公司编码，聊天按客户端消息编号的前缀，日志按链路编号的前缀），
再按“今天”重新造一遍；使用者自己的账套、聊天和公告不动。
"""
import datetime as dt
import decimal
import hashlib
import importlib.util
import io
import json
import pathlib
import random
import re
import time
import types
import zipfile
from xml.sax.saxutils import escape

import lib
from lib import api, at, check, log, one, rows, sql

D = decimal.Decimal
TRACE = '5eed50'  # 脚本写的日志、消息和通话，编号都以它开头，重跑时据此清理


def load(name):
    """读取旁边的数据文件；文件名带连字符，不能直接 import。"""
    path = pathlib.Path(__file__).parent / 'data' / f'{name}.py'
    spec = importlib.util.spec_from_file_location(f'seed_{name}_data', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(ctx):
    clock = Clock(ctx.today)
    seed_fms(clock)
    Chat(load('im'), clock).run()
    seed_system(load('system'), clock)


class Clock:
    """演示数据的“现在”。平时就是系统时间；用 SEED_TODAY 固定日期时取那天 18:00。"""

    def __init__(self, today):
        real = dt.datetime.now().replace(microsecond=0)
        self.today = today
        self.now = real if today == real.date() else at(today, '18:00')
        # 上午十点前跑脚本时，当天还没有像样的业务，最后一天算到前一天
        self.last = today if self.now.hour >= 10 else today - dt.timedelta(days=1)

    def past(self, moment, minutes=5):
        """不晚于现在：超出时取现在之前 minutes 分钟。"""
        return min(moment, self.now - dt.timedelta(minutes=minutes))


class Days:
    """数据文件里的相对日期。0 是今天，休息日取上一个工作日；负数往前、正数往后数工作日。"""

    NAMES = 'mon tue wed thu fri sat sun'.split()

    def __init__(self, clock):
        self.clock, self.today = clock, clock.today
        self.base = clock.today if lib.is_workday(clock.today) else lib.next_workday(clock.today, -1)

    def day(self, text):
        """'-3' 三个工作日前；'thu-1' 上一周的周四；'d-74' 74 天前，休息日往前取工作日。"""
        if text[0] == 'd':
            found = self.today + dt.timedelta(days=int(text[1:]))
            return found if lib.is_workday(found) else lib.next_workday(found, -1)
        if text[:3] in self.NAMES:
            return self.base + dt.timedelta(days=self.NAMES.index(text[:3]) - self.base.weekday() + 7 * int(text[3:]))
        return lib.next_workday(self.base, int(text)) if int(text) else self.base

    def moment(self, text):
        """'-3 10:20' → 时刻。"""
        day, clock = text.split()
        return at(self.day(day), clock)

    def fill(self, text, said=None):
        """把 {sat}、{+2} 写成说话那天的叫法，{sat_date}、{+2_date} 写成带星期的日期。"""
        def written(match):
            day = self.day('sat0' if match.group(1) == 'sat' else match.group(1))
            name = f'{day.month} 月 {day.day} 日（周{"一二三四五六日"[day.weekday()]}）' if match.group(2) else call_day(day, said)
            before = match.string[max(0, match.start() - 1):match.start()]
            return (' ' if name[0].isdigit() and '\u4e00' <= before <= '\u9fff' else '') + name
        return re.sub(r'\{(sat|[+-]?\d+)(_date)?\}', written, text)


def call_day(day, said):
    """说话那天会怎么称呼 day：明天、周六、下周二，更远的写日期。"""
    gap = (day - said).days
    if 0 <= gap <= 2:
        return ('今天', '明天', '后天')[gap]
    weeks = (day - said + dt.timedelta(days=said.weekday())).days // 7
    if weeks in (-1, 0, 1):
        return ('', '下', '上')[weeks] + '周' + '一二三四五六日'[day.weekday()]
    return f'{day.month} 月 {day.day} 日'


def mark(*parts):
    """固定的 32 位编号：同样的内容每次执行都一样，并且带着 TRACE 前缀。"""
    return TRACE + hashlib.md5('/'.join(map(str, parts)).encode()).hexdigest()[len(TRACE):]


def upsert(table, key, record, by='admin'):
    """按 key 找到上次写的那一行并更新，没有就新增；编号保持不变，已经打开的页面不会出现重复内容。"""
    where = ' AND '.join(f'`{name}` = {lib.quote(value)}' for name, value in key.items())
    found = one(f'SELECT id FROM `{table}` WHERE {where} ORDER BY deleted, id LIMIT 1')
    if not found:
        return lib.insert(table, {**key, **record}, by)[0]
    changes = {'deleted': 0, 'updater': str(lib.user_id(by)), 'update_time': record.get('create_time') or dt.datetime.now(), **record}
    sql(f'UPDATE `{table}` SET ' + ', '.join(f'`{name}` = {lib.quote(value)}' for name, value in changes.items())
        + f' WHERE id = {found["id"]}')
    return found['id']


# ---------- 小文件 ----------

def keep_file(user, name, content, directory, moment):
    """上传脚本生成的文件，返回地址；上次传过一样大的同名文件就直接用，大小变了才重新上传。"""
    content = content.encode() if isinstance(content, str) else content
    for row in rows('SELECT id, url, size FROM infra_file WHERE name = %s AND path LIKE %s AND deleted = 0', name, directory + '/%'):
        if row['size'] == len(content):
            return row['url']
        api('admin', 'DELETE', '/infra/file/delete', {'id': row['id']})
    url = lib.upload(user, name, content, directory)
    sql('UPDATE infra_file SET create_time = %s, update_time = %s WHERE url = %s', moment, moment, url)
    return url


def archive(parts):
    """把几个 XML 打成 Office 文件；时间固定，同样的内容每次都一样大。"""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as file:
        for name, text in parts.items():
            file.writestr(zipfile.ZipInfo(name, (2024, 1, 1, 0, 0, 0)), '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' + text,
                          zipfile.ZIP_DEFLATED)
    return buffer.getvalue()


def office(main, kind, body, extra=()):
    """Office 文件的外壳：main 是主文档的位置，kind 是它的类型，extra 是附带的部件 [(位置, 类型, 关系, 内容)]。"""
    base = 'http://schemas.openxmlformats.org'
    types_ = ''.join(f'<Override PartName="/{path}" ContentType="application/vnd.openxmlformats-officedocument.{sort}+xml"/>'
                     for path, sort in [(main, kind), *[(path, sort) for path, sort, _, _ in extra]])
    folder, _, name = main.rpartition('/')
    parts = {
        '[Content_Types].xml': f'<Types xmlns="{base}/package/2006/content-types"><Default Extension="rels" '
                               f'ContentType="application/vnd.openxmlformats-package.relationships+xml"/>{types_}</Types>',
        '_rels/.rels': f'<Relationships xmlns="{base}/package/2006/relationships"><Relationship Id="rId1" '
                       f'Type="{base}/officeDocument/2006/relationships/officeDocument" Target="{main}"/></Relationships>',
        main: body}
    if extra:
        parts[f'{folder}/_rels/{name}.rels'] = f'<Relationships xmlns="{base}/package/2006/relationships">' + ''.join(
            f'<Relationship Id="rId{i}" Type="{base}/officeDocument/2006/relationships/{relation}" Target="{path[len(folder) + 1:]}"/>'
            for i, (path, _, relation, _) in enumerate(extra, 1)) + '</Relationships>'
        parts.update({path: text for path, _, _, text in extra})
    return archive(parts)


def workbook(lines):
    """只有一张表的 xlsx。"""
    space = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'

    def cell(value, name):
        if isinstance(value, (int, float)):
            return f'<c r="{name}"><v>{value}</v></c>'
        return f'<c r="{name}" t="inlineStr"><is><t>{escape(str(value))}</t></is></c>'

    widths = [max(sum(2 if ord(c) > 255 else 1 for c in str(line[i])) for line in lines) + 4 for i in range(len(lines[0]))]
    columns = ''.join(f'<col min="{i}" max="{i}" width="{width}" customWidth="1"/>' for i, width in enumerate(widths, 1))
    body = ''.join(f'<row r="{r}">' + ''.join(cell(value, f'{chr(64 + c)}{r}') for c, value in enumerate(line, 1)) + '</row>'
                   for r, line in enumerate(lines, 1))
    return office('xl/workbook.xml', 'spreadsheetml.sheet.main',
                  f'<workbook {space} xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                  '<sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>',
                  [('xl/worksheets/sheet1.xml', 'spreadsheetml.worksheet', 'worksheet',
                    f'<worksheet {space}><cols>{columns}</cols><sheetData>{body}</sheetData></worksheet>')])


def document(lines):
    """第一段是标题，其余是正文的 docx。"""
    def paragraph(text, title):
        style = '<w:rPr><w:b/><w:sz w:val="36"/></w:rPr>' if title else '<w:rPr><w:sz w:val="24"/></w:rPr>'
        return f'<w:p><w:pPr><w:spacing w:after="160"/></w:pPr><w:r>{style}<w:t>{escape(text)}</w:t></w:r></w:p>'

    return office('word/document.xml', 'wordprocessingml.document.main',
                  '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
                  + ''.join(paragraph(text, i == 0) for i, text in enumerate(lines)) + '</w:body></w:document>')


# ========== 财务 ==========

def seed_fms(clock):
    data = load('fms')
    clear_account_set(data.COMPANY_CODE)
    fill_templates(data)
    book = Book(data, clock)
    book.open()
    book.configure()
    book.save_opening()
    for index in range(len(book.months)):
        book.keep(index)
    book.finish()


def clear_account_set(code):
    """删掉上次的账套，连同它名下全部数据和脚本留下的日志。"""
    sql("DELETE FROM system_operate_log WHERE type LIKE 'FMS %%' AND (trace_id LIKE %s OR user_agent = %s)", TRACE + '%', lib.AGENT)
    ids = tuple(row['id'] for row in rows('SELECT id FROM fms_account_set WHERE company_code = %s AND tenant_id = %s',
                                          code, lib.TENANT_ID))
    if not ids:
        return
    tables = rows("SELECT table_name AS name FROM information_schema.columns WHERE table_schema = %s "
                  "AND table_name LIKE 'fms\\_%%' AND column_name = 'account_set_id'", lib.DB['name'])
    sql(';\n'.join(f'DELETE FROM {row["name"]} WHERE account_set_id IN {lib.quote(ids)}' for row in tables))
    sql('DELETE FROM fms_account_set WHERE id IN %s', ids)
    log('清掉上次的账套')


def fill_templates(data):
    """科目模板和报表模板在上游的初始数据里是空的，没有它们账套不能初始化，报表也没有内容。"""
    found, ids = [], {}
    for text in data.SUBJECT_TEMPLATE.strip().splitlines():
        code, name, *rest = text.split()
        parent = next((found[ids[code[:size]] - 1] for size in (6, 4) if len(code) > size and code[:size] in ids), None)
        if parent:
            kind, category, cash = parent['type'], parent['category'], parent['cash']
        else:
            kind, category = map(int, rest.pop(0).split('.'))
            cash = '现金' in rest
        direction = {'借': 1, '贷': 2}[rest[0]] if rest and rest[0] in '借贷' else parent['balance_direction']
        ids[code] = len(found) + 1
        found.append({'id': len(found) + 1, 'code': code, 'name': name, 'parent_id': parent['id'] if parent else 0,
                      'type': kind, 'category': category, 'balance_direction': direction, 'cash': cash, 'status': 0,
                      'level': {4: 1, 6: 2, 8: 3}[len(code)], 'quantity_accounting': False})
    names = {row['code']: row['name'] for row in found}

    reports = []
    for kind, table in data.REPORT_TEMPLATES.items():
        for sort, text in enumerate(table.strip().splitlines()):
            cells = [cell.strip() for cell in text.split('|')] + ['']
            row_no, name, level, editable, row_id, formula, remark = cells[:7]
            if formula.startswith('='):
                formula = [formula[1:]]
            else:
                items = [(item[0], *item[1:].split('/')) for item in formula.split()]
                formula = [{'operator': operator, 'rules': int(rule), 'subjectName': names[code], 'subjectNumber': code}
                           for operator, code, rule in items]
            reports.append({'name': name, 'row_no': int(row_no), 'formula': formula, 'remark': remark or None,
                            'editable': bool(editable), 'sort': sort, 'row_id': int(row_id) if row_id else None,
                            'type': kind, 'category': 1 if kind > 2 else None, 'level': int(level)})
    for table, records in (('fms_subject_template', found), ('fms_report_template', reports)):
        sql(f'DELETE FROM {table}')
        lib.insert(table, records)
    log(f'科目模板 {len(found)} 个，报表模板 {len(reports)} 行')


class Book:
    """示例科技的账套：建账、记账、审核、结账。"""

    OWNER, KEEPER = 'tangke', 'yaolan'  # 唐可审核和结账，姚岚录凭证

    def __init__(self, data, clock):
        self.data, self.clock = data, clock
        this = clock.now.date().replace(day=1)
        closed = (this - dt.timedelta(days=32)).replace(day=1)  # 上上个月，最后一个已结账的月份
        self.start = closed.replace(month=1)
        self.months, month = [], self.start
        while month <= this:
            self.months.append(month)
            month = (month + dt.timedelta(days=32)).replace(day=1)
        self.times = {}  # 凭证编号 → (录入时间, 审核时间)
        self.files = []  # 本次用到的附件地址

    # ---------- 建账 ----------

    def open(self):
        self.id = api(self.OWNER, 'POST', '/fms/config/account-set/create', {
            **self.data.ACCOUNT_SET, 'mobile': lib.person('tangke')['mobile'], 'officeTelephone': lib.person('tangke')['mobile'],
            'email': 'finance@example.com'})
        api(self.OWNER, 'PUT', '/fms/config/account-set/initialize', {
            'accountSetId': self.id, 'currencyCode': 'RMB', 'startTime': at(self.start, '00:00'), 'standard': 1, 'level': 4,
            'subjectCodeRule': '4-2-2-2', 'ledgerBalanceMode': 1})
        api(self.OWNER, 'PUT', '/fms/config/account-user/update', {
            'accountSetId': self.id, 'members': [{'userId': lib.user_id(user), 'level': level} for user, level in self.data.MEMBERS]})
        for user in (self.OWNER, *(user for user, _ in self.data.MEMBERS)):
            api(user, 'PUT', '/fms/config/account-user/update-default-status', params={'accountSetId': self.id})
        log(f'账套 {self.id}，启用月份 {self.start:%Y-%m}，成员 {len(self.data.MEMBERS) + 1} 人')

    def get(self, path, **params):
        return api(self.OWNER, 'GET', path, {'accountSetId': self.id, **params})

    def post(self, path, body, method='POST', user=None):
        return api(user or self.OWNER, method, path, {'accountSetId': self.id, **body})

    def configure(self):
        for code, name, rate in self.data.CURRENCIES:
            self.post('/fms/config/currency/create', {'code': code, 'name': name, 'exchangeRate': rate})
        self.set_auxiliaries()
        self.set_subjects()
        for content in self.data.DIGESTS:
            self.post('/fms/config/digest/create', {'content': content}, user=self.KEEPER)
        for category, templates in self.data.VOUCHER_TEMPLATES.items():
            kind = self.post('/fms/config/voucher-template-category/create', {'name': category})
            for name, lines in templates:
                self.post('/fms/config/voucher-template/create', {'name': name, 'categoryId': kind, 'entries': [
                    {'subjectId': self.subjects[code]['id'], 'digest': digest, 'auxiliaries': self.auxiliaries(code, aux)}
                    for _, code, digest, *aux in lines]})
        self.word = next(word['id'] for word in self.get('/fms/config/voucher-word/list') if word['defaultStatus'])
        self.set_closing()

    def set_auxiliaries(self):
        """辅助核算项目。self.items：(类别, 简称) → 编号；self.short：编号 → 简称。"""
        self.post('/fms/config/auxiliary-type/create', {'name': '合同'})
        self.types = {row['name']: row['id'] for row in self.get('/fms/config/auxiliary-type/list')}
        last = len(self.months) - 1
        contracts = []
        for contract in self.data.CONTRACTS:
            customer, product, amount, first = contract
            if first <= last:
                begin = (self.start.replace(day=15) + dt.timedelta(days=round(first * 30.4))).replace(day=1)
                contracts.append((self.data.contract_name(contract), f'HT{begin:%Y%m}{len(contracts) + 1:02}',
                                  f'{customer} · {product}', f'{begin:%Y-%m} 起 12 个月，每月 {amount:,} 元（不含税）'))
        people = sorted(lib.people(), key=lambda row: (row['joined'], row['id']))
        depts = rows('SELECT name FROM system_dept WHERE tenant_id = %s AND deleted = 0 AND parent_id > 0 ORDER BY id', lib.TENANT_ID)
        groups = {
            '客户': self.data.CUSTOMERS, '供应商': self.data.SUPPLIERS, '合同': contracts,
            '职员': [(p['name'], f'E{i:03}', p['name'], f'{p["dept"]} · {p["post"]}') for i, p in enumerate(people, 1)],
            '项目': [(short, code, name, f'客户：{customer}') for short, code, name, customer in self.data.PROJECTS],
            '部门': [(row['name'], f'D{i:02}', row['name'], None) for i, row in enumerate(depts, 1)],
        }
        self.items, self.short = {}, {}
        for kind, items in groups.items():
            for short, code, name, remark in items:
                self.add_item(kind, short, {'code': code, 'name': name, 'remark': remark})
        for short, code, name, about in self.data.GOODS:
            self.add_item('存货', short, {'code': code, 'name': name, 'specification': about, 'unit': '台'})
        log(f'辅助核算项目 {len(self.items)} 个')

    def add_item(self, kind, short, fields):
        found = self.post('/fms/config/auxiliary-item/create', {'auxiliaryTypeId': self.types[kind], **fields})
        self.items[kind, short], self.short[found] = found, short

    def set_subjects(self):
        """按公司的核算习惯增加明细科目，打开辅助核算和数量核算。"""
        def refresh():
            self.subjects = {row['code']: row for row in self.get('/fms/config/subject/list')}

        refresh()
        fields = ('id', 'code', 'name', 'parentId', 'type', 'category', 'balanceDirection', 'auxiliaryTypeIds', 'currencyIds',
                  'quantityAccounting', 'quantityUnit', 'cash')
        for text in self.data.COMPANY_SUBJECTS.strip().splitlines():
            code, name, *options = text.split()
            options = dict(option.split(':') for option in options)
            changes = {'auxiliaryTypeIds': [self.types[kind] for kind in options.get('辅助', '').split(',') if kind]}
            if '数量' in options:
                changes.update(quantityAccounting=True, quantityUnit=options['数量'])
            if name == '*':
                self.post('/fms/config/subject/update', {**{key: self.subjects[code].get(key) for key in fields}, **changes}, 'PUT')
                continue
            parent = self.subjects[code[:-2]]
            self.post('/fms/config/subject/create', {
                **{key: parent.get(key) for key in fields}, 'id': None, 'code': code, 'name': name, 'parentId': parent['id'],
                'currencyIds': [], 'quantityAccounting': False, 'quantityUnit': None, **changes})
        refresh()
        kinds = {number: name for name, number in self.types.items()}
        self.kinds = {code: [kinds[i] for i in row.get('auxiliaryTypeIds') or []] for code, row in self.subjects.items()}

    def auxiliaries(self, code, aux):
        """分录的辅助核算：aux 是简称，顺序和科目上的类别一致。"""
        check(len(self.kinds[code]) == len(aux), f'科目 {code} 要填 {self.kinds[code]}，给了 {aux}')
        return [{'typeId': self.types[kind], 'itemId': self.items[kind, short]} for kind, short in zip(self.kinds[code], aux)]

    def set_closing(self):
        """结账方案和结账模板。"""
        number = {code: row['id'] for code, row in self.subjects.items()}

        def rule(side, code, ratio, digest):
            return {'subjectId': number[code], 'digest': digest, 'direction': side, 'amountRatio': ratio}

        name, source, target = self.data.RESEARCH_SCHEME
        self.post('/fms/closing/scheme/create', {
            'name': name, 'periodEnd': True, 'subjectId': number[source], 'formulaRule': 0, 'timeType': 1, 'voucherWordId': self.word,
            'subjects': [rule(1, target, 100, name), rule(2, source, 100, name)]})
        month = f'{self.start:%Y-%m}'
        self.schemes = {row['name']: row for row in self.get('/fms/closing/scheme/list', month=month)}
        # 预置的所得税率是 25%，公司符合小型微利企业条件，实际税负 5%
        self.post('/fms/closing/scheme/update-special-settings', {
            'id': self.schemes['计提所得税']['id'], 'voucherWordId': self.word,
            'subjects': [rule(1, '5801', 5, '计提企业所得税'), rule(2, '222111', 5, '计提企业所得税')]}, 'PUT')

        leaf = self.data.LEAF
        presets = {row['id']: row['preset_code'] for row in rows(
            'SELECT id, preset_code FROM fms_closing_template WHERE account_set_id = %s AND deleted = 0', self.id)}
        templates = self.get('/fms/closing/template/list')
        for row in templates:
            fixed = self.data.FIXED_CLOSING_TEMPLATES.get(presets[row['id']])
            subjects = [rule(side, code, 100, row['name']) for side, code in fixed] if fixed else [
                {**{key: item[key] for key in ('digest', 'direction', 'amountRatio')},
                 'subjectId': number[leaf.get(item['subjectCode'], item['subjectCode'])]} for item in row['subjects']]
            self.post('/fms/closing/template/update', {
                **{key: row.get(key) for key in ('id', 'name', 'category', 'periodEnd', 'subjectId', 'formulaRule', 'timeType', 'sort')},
                'subjects': subjects}, 'PUT')
        for category, name, source, items in self.data.CLOSING_TEMPLATES:
            sort = 10 + max([row['sort'] for row in templates if row['category'] == category], default=0)
            self.post('/fms/closing/template/create', {
                'name': name, 'category': category, 'periodEnd': True, 'subjectId': number[source] if source else None,
                'formulaRule': 0 if source else None, 'timeType': 1 if source else None, 'sort': sort,
                'subjects': [rule(side, code, ratio, name) for side, code, ratio in items]})

    # ---------- 期初 ----------

    def save_opening(self):
        """期初余额。未分配利润是资产减去负债和其他权益的差额。"""
        opening, held = {}, {}
        for text in self.data.OPENING.strip().splitlines():
            code, aux, amount, *quantity = [cell.strip() for cell in text.split('|')]
            key = (code, (aux,) if aux else ())
            opening[key] = D(amount) * self.sign(code)
            if quantity:
                held[key] = D(quantity[0])
        for contract in self.data.CONTRACTS:
            customer, _, amount, first = contract
            if first < 0:
                opening['2203', (customer, self.data.contract_name(contract))] = -D(amount * (first + 12))
        opening['310415', ()] = -sum(opening.values())
        self.opening, self.held = opening, held

        balances = {}
        for (code, aux), amount in opening.items():
            amounts = {'openingAmount': amount * self.sign(code), 'yearOpeningAmount': amount * self.sign(code)}
            if (code, aux) in held:
                amounts.update(openingQuantity=held[code, aux], yearOpeningQuantity=held[code, aux])
            row = balances.setdefault(code, {'subjectId': self.subjects[code]['id']})
            if aux:
                items = [item['itemId'] for item in self.auxiliaries(code, aux)]
                row.setdefault('assistBalances', []).append({'auxiliaryItemIds': items, **amounts})
                for key, value in amounts.items():
                    row[key] = row.get(key, 0) + value
            else:
                row.update(amounts)
        self.post('/fms/config/initial-balance/save', {'balances': list(balances.values())}, 'PUT', self.KEEPER)
        trial = self.get('/fms/config/initial-balance/trial-balance')
        check(trial['balanced'], f'期初试算不平衡：{trial}')
        self.balance, self.stock = dict(opening), dict(held)
        log(f'期初余额 {len(balances)} 个科目，试算平衡')

    def sign(self, code):
        return 1 if self.subjects[code]['balanceDirection'] == 1 else -1

    def refresh(self):
        """从凭证重新汇总余额，连同后端生成的结转凭证。"""
        self.balance, self.stock = dict(self.opening), dict(self.held)
        found = rows('''
            SELECT e.subject_code AS code, e.auxiliaries, SUM(e.debit_amount - e.credit_amount) AS amount,
                   SUM(IF(e.debit_amount <> 0, e.quantity, -e.quantity)) AS quantity
            FROM fms_voucher_entry e JOIN fms_voucher v ON v.id = e.voucher_id AND v.deleted = 0
            WHERE e.account_set_id = %s AND e.deleted = 0 GROUP BY e.subject_code, e.auxiliaries''', self.id)
        for row in found:
            code = str(row['code'])
            items = {item['typeId']: self.short[item['itemId']] for item in lib.json.loads(row['auxiliaries'] or '[]')}
            key = (code, tuple(items[self.types[kind]] for kind in self.kinds[code]))
            self.balance[key] = self.balance.get(key, D(0)) + D(str(row['amount']))
            if row['quantity'] and D(str(row['quantity'])):
                self.stock[key] = self.stock.get(key, D(0)) + D(str(row['quantity']))

    def state(self, code, quantity=False):
        """科目现在的余额：{辅助项目: 金额}，借方为正；quantity 为真时取数量。"""
        source = self.stock if quantity else self.balance
        return {aux: value for (found, aux), value in source.items() if found == code and value}

    # ---------- 逐月记账 ----------

    def keep(self, index):
        month, left = self.months[index], len(self.months) - 1 - index
        after = (month + dt.timedelta(days=32)).replace(day=1)
        days = [day for day in (month + dt.timedelta(days=i) for i in range((after - month).days)) if lib.is_workday(day)]

        def vary(key, base, spread=0.06, step=0.01):
            ratio = 1 + random.Random(f'{month} {key}').uniform(-spread, spread)
            return self.data.money((D(base) * D(ratio) / D(str(step))).quantize(D(1)) * D(str(step)))

        found = self.data.month_vouchers(index, left, month.month, self.state, vary)
        for voucher in found:
            voucher.date = days[voucher.day - 1 if voucher.day > 0 else voucher.day]
        if left >= 2:
            found = self.merge(found)
        if left == 0:
            found = [voucher for voucher in found if voucher.date <= self.clock.last]
        found.sort(key=lambda voucher: voucher.date)
        numbers = [self.create(voucher, number) for number, voucher in enumerate(found, 1)]
        self.attach(numbers, month, left)
        self.review(numbers, found, left)
        if left:
            self.close(month, left)
        self.refresh()

    @staticmethod
    def merge(vouchers):
        """较早的月份把同一组业务合并成一张汇总凭证，日期取最晚的一笔。"""
        groups = {}
        for voucher in vouchers:
            group = groups.setdefault(voucher.group, type(voucher)(date=voucher.date, digest=voucher.digest, lines=[]))
            group.date = max(group.date, voucher.date)
            for item in voucher.lines:
                item.note = item.note or voucher.digest
                same = next((x for x in group.lines if (x.side, x.code, x.aux, x.note) == (item.side, item.code, item.aux, item.note)), None)
                if same and not item.qty:
                    same.amount += item.amount
                else:
                    group.lines.append(item)
        for group in groups.values():
            group.lines.sort(key=lambda item: item.side == '贷')
        return list(groups.values())

    def create(self, voucher, number):
        entries = []
        for item in voucher.lines:
            entry = {'subjectId': self.subjects[item.code]['id'], 'digest': item.note or voucher.digest,
                     'debitAmount' if item.side == '借' else 'creditAmount': item.amount, 'auxiliaries': self.auxiliaries(item.code, item.aux)}
            if item.qty:
                entry.update(quantity=item.qty, unitPrice=item.amount / item.qty)
            entries.append(entry)
        found = self.post('/fms/voucher/create', {
            'voucherWordId': self.word, 'voucherNumber': number, 'voucherTime': at(voucher.date, '00:00'), 'entries': entries,
            'attachmentCount': random.Random(f'{voucher.date} {number}').choice((1, 1, 2, 2, 3, 4, 6))}, user=self.KEEPER)
        minutes = 9 * 60 + 20 + (number * 37) % 480  # 当天 9:20 到 17:20 之间
        entered = self.clock.past(at(voucher.date, f'{minutes // 60:02}:{minutes % 60:02}'))
        self.times[found] = [entered, None]
        return found

    def attach(self, numbers, month, left):
        """给最近两个月的几张凭证传附件。"""
        if left > 1:
            return
        for name, content, place in self.data.attachments(month):
            if place < len(numbers):
                url = keep_file(self.KEEPER, name, content, 'fms', self.times[numbers[place]][0])
                self.files.append(url)
                self.post('/fms/voucher/update-attachments', {'id': numbers[place], 'attachmentUrls': [url]}, 'PUT', self.KEEPER)
        if not left:  # 换了日期重跑时，上次的附件已经没有凭证引用
            for row in rows("SELECT id FROM infra_file WHERE path LIKE 'fms/%%' AND deleted = 0 AND url NOT IN %s", tuple(self.files)):
                api('admin', 'DELETE', '/infra/file/delete', {'id': row['id']})

    def review(self, numbers, vouchers, left):
        """唐可审核。上个月末的三张和这个月最近几天录的留着待审核。"""
        waiting = set()
        if left == 1:
            waiting = set(numbers[-3:])
        elif left == 0:
            recent = lib.workdays(4, self.clock.last)[0]
            waiting = {number for number, voucher in zip(numbers, vouchers) if voucher.date >= recent}
        passed = [number for number in numbers if number not in waiting]
        if passed:
            self.post('/fms/voucher/update-review-status', {'ids': passed, 'status': 1}, 'PUT')
        for number in passed:
            entered = self.times[number][0]
            self.times[number][1] = self.clock.past(at(lib.next_workday(entered.date()), f'{16 + number % 2}:{number * 7 % 60:02}'), 3)

    def close(self, month, left):
        """生成结转凭证；上上个月及以前直接结账。"""
        names = [self.data.RESEARCH_SCHEME[0], '计提地税', '转出未交增值税', '计提所得税', '结转损益']
        after = (month + dt.timedelta(days=32)).replace(day=1)
        moment = self.clock.past(at(lib.next_workday(after - dt.timedelta(days=1), 3), '15:10'), 20)
        made = self.post('/fms/closing/voucher/generate-list', {
            'ids': [self.schemes[name]['id'] for name in names], 'month': f'{month:%Y-%m}'}, user=self.KEEPER)
        for number in made:
            self.times[number] = [moment, None]
        if month.month == 12:
            self.refresh()
            profit = -self.state('3103').get((), D(0))
            lines = [self.data.dr('3103', profit), self.data.cr('310415', profit)] if profit > 0 else [
                self.data.dr('310415', -profit), self.data.cr('3103', -profit)]
            voucher = type(lines[0])(date=month.replace(day=31), digest='结转全年净利润', lines=lines)
            count = one('SELECT MAX(voucher_number) AS n FROM fms_voucher WHERE account_set_id = %s AND deleted = 0 AND '
                        'voucher_time >= %s AND voucher_time < %s', self.id, month, after)['n']
            number = self.create(voucher, count + 1)
            self.post('/fms/voucher/update-review-status', {'ids': [number], 'status': 1}, 'PUT')
            self.times[number] = [moment, self.clock.past(moment + dt.timedelta(minutes=35), 3)]
        overview = self.get('/fms/closing/period/overview', month=f'{month:%Y-%m}')
        if left == 1:
            check(overview['pendingVoucherCount'] == 3 and overview['balanceSheetBalanced'], f'{month:%Y-%m} 结账检查不对：{overview}')
            return
        check(overview['canClose'], f'{month:%Y-%m} 还不能结账：{overview}')
        self.post('/fms/closing/period/close', {'month': f'{month:%Y-%m}'}, 'PUT')
        done = self.clock.past(at(lib.next_workday(after - dt.timedelta(days=1), 5), '10:40'))
        sql('UPDATE fms_closing_period SET create_time = %s, update_time = %s WHERE account_set_id = %s AND closing_time >= %s',
            done, done, self.id, month)
        self.closed = getattr(self, 'closed', []) + [(month, done)]

    def finish(self):
        """把录入、审核时间改到业务发生的时候。"""
        begin = self.start + dt.timedelta(days=4)
        self.opened = at(begin if lib.is_workday(begin) else lib.next_workday(begin), '09:30')
        statements = [f'UPDATE fms_account_set SET create_time = {lib.quote(self.opened)}, update_time = {lib.quote(self.opened)} WHERE id = {self.id}']
        for number, (entered, checked) in self.times.items():
            statements.append(f'UPDATE fms_voucher SET create_time = {lib.quote(entered)}, update_time = {lib.quote(checked or entered)} WHERE id = {number}')
            statements.append(f'UPDATE fms_voucher_entry SET create_time = {lib.quote(entered)}, update_time = {lib.quote(entered)} WHERE voucher_id = {number}')
        sql(';\n'.join(statements))
        count = one('SELECT COUNT(*) AS n, SUM(status = 0) AS waiting FROM fms_voucher WHERE account_set_id = %s AND deleted = 0', self.id)
        log(f'凭证 {count["n"]} 张，待审核 {count["waiting"]} 张，已结账 {len(self.closed)} 个月')
        self.date_logs()

    def date_logs(self):
        """操作日志是异步写入的：等它写完，再改成业务时间，并留下标记供下次清理。"""
        size, found = -1, []
        while len(found) != size:
            size = len(found)
            time.sleep(0.6)
            found = rows("SELECT id, sub_type, biz_id, action FROM system_operate_log WHERE type LIKE 'FMS %%' AND user_agent = %s ORDER BY id", lib.AGENT)
        moment, done, changes = self.opened, dict(self.closed), []
        ends = {month: self.clock.past(at(lib.next_workday((month + dt.timedelta(days=32)).replace(day=1) - dt.timedelta(days=1), 3), '15:10'), 20)
                for month in self.months}
        reviews = iter(self.months)
        for row in found:
            month = re.search(r'(\d{4})-(\d\d)期间', row['action'])
            month = month and dt.date(int(month.group(1)), int(month.group(2)), 1)
            if row['sub_type'] == '审核凭证':
                month = next(reviews, self.months[-1])
                last = [checked for _, checked in self.times.values() if checked and checked.date() <= ends[month].date()]
                when = max(last, default=ends[month])
            elif row['sub_type'] == '结账':
                when = done[month]
            elif row['sub_type'] == '生成结转凭证':
                when = ends[month]
            elif row['biz_id'] in self.times and row['sub_type'] in ('创建凭证', '更新凭证附件'):
                when = self.times[row['biz_id']][0] + dt.timedelta(minutes=2 * (row['sub_type'] != '创建凭证'))
            else:  # 建账当天逐项配置
                moment += dt.timedelta(seconds=random.Random(row['id']).randint(20, 95))
                when = moment
            when = lib.quote(self.clock.past(when, 1))
            changes.append(f'UPDATE system_operate_log SET trace_id = {lib.quote(mark("log", row["id"]))}, create_time = {when}, update_time = {when} WHERE id = {row["id"]}')
        sql(';\n'.join(changes))


# ========== 即时通讯 ==========

class Chat:
    """企业聊天：把 data/im.py 里的对话写成消息，再补齐群成员、好友、已读位置和通话记录。

    消息用 SQL 写：接口只能以“现在”发送，聊天需要分布在最近一个月里。编号按时间递增，页面靠它判断先后和未读。
    """

    TEXT, IMAGE, FILE, MERGE, CARD, FACE, MATERIAL = 101, 102, 105, 107, 108, 115, 125
    RECALL, FRIEND_ADD, CALL_START, CALL_END = 2101, 1204, 1610, 1611
    CREATE, QUIT, INVITE, ENTER, DISSOLVE, ADD_ADMIN, NOTICE, PIN, BAN = 1501, 1504, 1509, 1510, 1511, 1517, 1519, 1531, 1533
    REASONS = {'拒绝': 2, '取消': 3, '无人接听': 4, '忙线': 5, '异常': 9}

    def __init__(self, data, clock):
        self.data, self.clock, self.days = data, clock, Days(clock)
        people = lib.people()
        self.ids = {row['username']: row['id'] for row in people}
        self.names = {row['username']: row['name'] for row in people}
        self.depts = {row['username']: row['dept'] for row in people}
        self.joined = {row['username']: at(row['joined'], '10:20') for row in people}
        self.talks = {}  # 对话 → 消息；群聊的键是群名，私聊的键是排好序的两个用户名
        self.marks = {}  # (对话, 用户) → 他读到第几行
        self.calls = []

    def run(self):
        self.clear()
        self.save_faces()
        self.save_words()
        self.save_channels()
        self.save_friends()
        self.save_groups()
        self.read_script()
        self.save_messages()
        self.save_calls()
        self.save_reads()

    def clear(self):
        """删掉上次写的消息和通话；群、频道、表情留着编号，后面按名称更新。"""
        self.groups = {name: row['id'] for name, group in self.data.GROUPS.items() if (row := one(
            'SELECT id FROM im_group WHERE name = %s AND owner_user_id = %s ORDER BY deleted, id LIMIT 1', name, self.ids[group['owner']]))}
        for table, column in (('im_private_message', 'client_message_id'), ('im_group_message', 'client_message_id'),
                              ('im_rtc_participant', 'room'), ('im_rtc_call', 'room')):
            sql(f'DELETE FROM {table} WHERE {column} LIKE %s', TRACE + '%')

    def draw(self, name, content, directory, moment):
        return keep_file('admin', f'{name}.svg', content, f'im/{directory}', moment)

    # ---------- 表情、敏感词 ----------

    def save_faces(self):
        moment, size = self.days.moment('d-150 14:30'), {'width': self.data.FACE_SIZE, 'height': self.data.FACE_SIZE}
        words = {word for _, _, _, words in self.data.FACE_PACKS for word in words} | {w for words in self.data.USER_FACES.values() for w in words}
        self.faces = {word: self.draw(word, self.data.face(word), 'face', moment) for word in sorted(words)}
        for sort, (name, status, icon, words) in enumerate(self.data.FACE_PACKS, 1):
            pack = upsert('im_face_pack', {'name': name}, {'icon': self.faces[icon], 'sort': sort, 'status': status, 'create_time': moment})
            for i, word in enumerate(words, 1):
                upsert('im_face_pack_item', {'pack_id': pack, 'name': word},
                       {'url': self.faces[word], 'sort': i, 'status': 0, 'create_time': moment, **size})
        for number, (user, words) in enumerate(self.data.USER_FACES.items()):
            for i, word in enumerate(words, 1):
                kept = self.days.moment(f'd-{12 + number * 9 + i} 12:{10 + i * 7}')
                upsert('im_face_user_item', {'user_id': self.ids[user], 'name': word},
                       {'url': self.faces[word], 'sort': i, 'create_time': max(kept, self.joined[user]), **size}, user)
        log(f'表情 {len(self.faces)} 个')

    def save_words(self):
        """敏感词走接口，后端的缓存会一起更新。"""
        found = {row['word']: row for row in rows('SELECT id, word, status FROM im_sensitive_word WHERE deleted = 0')}
        words = [(word, 0) for word in self.data.SENSITIVE_WORDS] + [(word, 1) for word in self.data.SENSITIVE_WORDS_OFF]
        for i, (word, status) in enumerate(words):
            if word not in found:
                number = api('admin', 'POST', '/im/manager/sensitive-word/create', {'word': word, 'status': status})
                lib.backdate('im_sensitive_word', number, self.days.moment(f'd-{160 - i * 7} 15:{10 + i}'))
            elif found[word]['status'] != status:
                api('admin', 'PUT', '/im/manager/sensitive-word/update', {'id': found[word]['id'], 'word': word, 'status': status})

    # ---------- 频道 ----------

    def save_channels(self):
        opened, channels, colors = self.days.moment('d-210 10:00'), {}, {}
        for sort, (code, name, letter, color, status) in enumerate(self.data.CHANNELS, 1):
            avatar = self.draw(name, self.data.channel_avatar(letter, color), 'channel', opened)
            channels[code] = upsert('im_channel', {'code': code}, {
                'name': name, 'avatar': avatar, 'sort': sort, 'status': status, 'create_time': opened})
            colors[code] = color
        self.materials, sent = {}, {number: [] for number in channels.values()}
        found = sorted(self.data.MATERIALS, key=lambda row: self.days.moment(row[3]) if row[3] else self.clock.now)
        for code, title, summary, when, receivers, body in found:
            pushed = self.days.moment(when) if when else None
            written = self.clock.past(pushed - dt.timedelta(minutes=47) if pushed else self.days.moment('-1 16:20'), 30)
            link = body if body.startswith('https://') else None
            fields = {'type': 2 if link else 1, 'title': title, 'summary': summary, 'url': link,
                      'cover_url': self.draw(f'封面-{title}', self.data.cover(colors[code], title), 'channel', written)}
            number = upsert('im_channel_material', {'channel_id': channels[code], 'title': title}, {
                **fields, 'content': None if link else page_html(self.days.fill(body)), 'create_time': written})
            content = {'materialId': number, 'channelId': channels[code], 'type': fields['type'], 'title': title,
                       'coverUrl': fields['cover_url'], 'summary': summary}
            if link:
                content['url'] = link
            self.materials[title] = content
            if pushed and pushed <= self.clock.now:
                users = None if receivers == '*' else [self.ids[user] for user in receivers.split()]
                message = upsert('im_channel_message', {'channel_id': channels[code], 'material_id': number}, {
                    'type': self.MATERIAL, 'content': pack(content), 'receiver_user_ids': joined(users), 'send_time': pushed, 'create_time': pushed})
                sent[channels[code]].append((message, title, pushed, users))
        self.save_channel_reads(sent)
        log(f'频道 {len(channels)} 个，素材 {len(self.materials)} 篇，推送 {sum(map(len, sent.values()))} 次')

    def save_channel_reads(self, sent):
        """每个人在每个频道看到哪一条：最近一天半的推送有一部分人还没看。"""
        records = []
        for channel, messages in sent.items():
            for user, number in self.ids.items():
                seen = None
                for message, title, pushed, users in messages:
                    if users and number not in users:
                        continue
                    fresh = self.clock.now - pushed < dt.timedelta(hours=36)
                    if title in self.data.CHANNEL_UNREAD.get(user, ()) or (
                            fresh and user not in self.data.CHANNEL_UNREAD and random.Random(f'{title} {user}').random() < 0.45):
                        break
                    seen = (message, pushed)
                if seen:
                    records.append({'user_id': number, 'conversation_type': 3, 'target_id': channel, 'message_id': seen[0],
                                    'read_time': self.clock.past(max(seen[1], self.joined[user]) + dt.timedelta(minutes=random.Random(f'{channel} {user}').randint(4, 380)), 2)})
        self.replace_reads(records)

    def replace_reads(self, records):
        """已读位置每人每个对话只有一行，先删再写。"""
        if records:
            keys = ', '.join(f"({r['user_id']}, {r['conversation_type']}, {r['target_id']})" for r in records)
            sql(f'DELETE FROM im_conversation_read WHERE (user_id, conversation_type, target_id) IN ({keys})')
            for record in records:
                record.update(create_time=record['read_time'], creator=str(record['user_id']), updater=str(record['user_id']))
            lib.insert('im_conversation_read', records)

    # ---------- 好友 ----------

    def save_friends(self):
        self.pairs, friends, requests = set(), {}, []
        for line in self.data.FRIENDS.strip().splitlines():
            user, _, others = line.partition(':')
            for other in others.split():
                dice, since = random.Random(f'{user} {other}'), max(self.joined[user], self.joined[other])
                added = since.replace(hour=0, minute=0) + dt.timedelta(days=dice.randint(1, 24), minutes=dice.randint(560, 1060), seconds=dice.randint(3, 56))
                added = self.clock.past(added, 60 * 24 * 9)
                asker, answerer = (user, other) if dice.random() < 0.5 else (other, user)
                source = dice.choices((1, 2, 4), (6, 3, 1))[0]
                self.pairs.add(tuple(sorted((user, other))))
                for one_side, friend in ((asker, answerer), (answerer, asker)):
                    friends[one_side, friend] = {
                        'user_id': self.ids[one_side], 'friend_user_id': self.ids[friend], 'silent': False, 'display_name': '', 'add_source': source,
                        'pinned': False, 'blocked': False, 'status': 0, 'add_time': added, 'delete_time': None, 'create_time': added,
                        'creator': str(self.ids[one_side]), 'updater': str(self.ids[one_side])}
                requests.append((asker, answerer, added - dt.timedelta(minutes=dice.randint(1, 95)), f'我是{self.depts[asker]}的{self.names[asker]}',
                                 True, added, None, source))
                self.say(tuple(sorted((user, other))), -1, added, asker, self.FRIEND_ADD,
                         {'operatorUserId': self.ids[answerer], 'friendUserId': self.ids[asker]}, mark('friend', user, other))
        for user, friend, change in self.data.FRIEND_MARKS:
            row, (name, _, note) = friends[user, friend], change.partition(' ')
            changed = self.clock.past(row['add_time'] + dt.timedelta(days=3, minutes=17), 60 * 24)
            row.update({'置顶': {'pinned': True}, '免打扰': {'silent': True}, '拉黑': {'blocked': True}, '备注': {'display_name': note},
                        '删除': {'status': 1, 'delete_time': changed}}[name], update_time=changed)
        for asker, answerer, when, words, result, handled, answer in self.data.FRIEND_REQUESTS:
            asked = self.days.moment(when)
            if asked <= self.clock.now:
                requests.append((asker, answerer, asked, words, result, self.days.moment(handled) if handled else None, answer, 1))
        requests.sort(key=lambda row: row[2])
        pairs = ', '.join(f"({self.ids[a]}, {self.ids[b]}), ({self.ids[b]}, {self.ids[a]})" for a, b in {tuple(sorted(row[:2])) for row in requests})
        sql(f'DELETE FROM im_friend WHERE (user_id, friend_user_id) IN ({pairs}); '
            f'DELETE FROM im_friend_request WHERE (from_user_id, to_user_id) IN ({pairs})')
        lib.insert('im_friend', sorted(friends.values(), key=lambda row: row['add_time']))
        lib.insert('im_friend_request', [{
            'from_user_id': self.ids[asker], 'to_user_id': self.ids[answerer], 'apply_content': words, 'add_source': source, 'display_name': '',
            'handle_result': {None: 0, True: 1, False: 2}[result], 'handle_time': handled, 'handle_content': answer, 'create_time': asked,
            'update_time': handled or asked, 'creator': str(self.ids[asker]), 'updater': str(self.ids[answerer] if handled else self.ids[asker])}
            for asker, answerer, asked, words, result, handled, answer, source in requests])
        log(f'好友 {len(self.pairs)} 对，申请 {len(requests)} 条')

    # ---------- 群 ----------

    def save_groups(self):
        self.members, self.notices = {}, {}
        for name, group in self.data.GROUPS.items():
            created = self.days.moment(group['created'])
            banned, reason = group.get('banned', (None, None))
            banned = self.days.moment(banned) if banned else None
            dissolved = self.days.moment(group['dissolved']) if 'dissolved' in group else None
            record = {'name': name, 'owner_user_id': self.ids[group['owner']], 'avatar': '', 'notice': group['notice'], 'banned': bool(banned),
                      'banned_reason': reason, 'banned_time': banned, 'status': 1 if dissolved else 0, 'dissolved_time': dissolved, 'muted_all': False,
                      'join_approval': group.get('approval', False), 'pinned_message_ids': None, 'create_time': created, 'deleted': 0,
                      'update_time': max(filter(None, (created, banned, dissolved)))}
            if name in self.groups:
                sql('UPDATE im_group SET ' + ', '.join(f'`{key}` = {lib.quote(value)}' for key, value in record.items())
                    + f' WHERE id = {self.groups[name]}')
            else:
                self.groups[name] = lib.insert('im_group', record, group['owner'])[0]
            self.notices[name] = group['notice']
            self.gather(name, group, created)
            if banned:
                self.say(name, 10 ** 6, banned, 'admin', self.BAN, {'operatorUserId': self.ids['admin'], 'banned': True})
            if dissolved:
                self.say(name, 10 ** 6, dissolved, group['owner'], self.DISSOLVE, {'operatorUserId': self.ids[group['owner']]})
                for member in self.members[name].values():
                    member.quit = dissolved
        self.save_group_requests()

    def gather(self, name, group, created):
        """群成员从什么时候开始在群里。比群晚入职的人，入职当天由群主拉进来；申请入群的，从同意时算起。"""
        owner, admins = group['owner'], group['admins'].split()
        users = [user for user in self.ids if user != owner] if group['members'] == '*' else [*admins, *group['members'].split()]
        users = [user for user in dict.fromkeys([*admins, *users]) if user != owner]
        approved = {user: self.days.moment(handled) for found, user, _, _, handler, agreed, handled, _ in map(padded, self.data.GROUP_REQUESTS)
                    if found == name and agreed}
        members = {owner: types.SimpleNamespace(join=created, quit=None, role=1, source=None, inviter=None)}
        for user in users:
            join = approved.get(user) or max(created, self.joined[user])
            members[user] = types.SimpleNamespace(join=join, quit=None, role=2 if user in admins else 3,
                                                  source=4 if user in approved else 2, inviter=None if user in approved else owner)
        self.members[name] = members
        first = [user for user in users if members[user].join == created]
        operator = {'operatorUserId': self.ids[owner]}
        self.say(name, -3, created, owner, self.CREATE, {**operator, 'memberUserIds': [self.ids[user] for user in first]}, mark('create', name))
        if any(user in first for user in admins):
            self.say(name, -2, created + dt.timedelta(minutes=2, seconds=11), owner, self.ADD_ADMIN,
                     {**operator, 'memberUserIds': [self.ids[user] for user in admins if user in first]})
        for user in users:
            if user in approved:
                self.say(name, -1, members[user].join, user, self.ENTER, {
                    'operatorUserId': self.ids[user], 'entrantUserId': self.ids[user], 'addSource': 4}, mark('join', name, user))
            elif user not in first:
                self.say(name, -1, members[user].join, owner, self.INVITE, {**operator, 'memberUserIds': [self.ids[user]]}, mark('join', name, user))

    def save_group_requests(self):
        records = []
        for name, user, when, words, handler, agreed, handled, answer in map(padded, self.data.GROUP_REQUESTS):
            asked = self.days.moment(when)
            if asked > self.clock.now:
                continue
            handled = self.days.moment(handled) if handler else None
            records.append({
                'group_id': self.groups[name], 'user_id': self.ids[user], 'apply_content': words, 'add_source': 4, 'inviter_user_id': None,
                'handle_result': (1 if agreed else 2) if handler else 0, 'handle_user_id': self.ids[handler] if handler else None,
                'handle_content': answer, 'handle_time': handled, 'create_time': asked, 'update_time': handled or asked,
                'creator': str(self.ids[user]), 'updater': str(self.ids[handler or user])})
        sql('DELETE FROM im_group_request WHERE group_id IN %s', tuple(self.groups.values()))
        lib.insert('im_group_request', sorted(records, key=lambda row: row['create_time']))

    def save_members(self):
        records = []
        for name, members in self.members.items():
            group = self.data.GROUPS[name]
            for user, member in members.items():
                if member.join > self.clock.now:
                    continue
                records.append({
                    'group_id': self.groups[name], 'user_id': self.ids[user], 'display_user_name': group.get('names', {}).get(user, ''),
                    'group_remark': group.get('remarks', {}).get(user, ''), 'silent': user in group.get('quiet', '').split(),
                    'status': 1 if member.quit else 0, 'role': member.role, 'join_time': member.join, 'add_source': member.source,
                    'inviter_user_id': self.ids[member.inviter] if member.inviter else None, 'quit_time': member.quit, 'mute_end_time': None,
                    'create_time': member.join, 'update_time': member.quit or member.join, 'creator': str(self.ids[member.inviter or user])})
        sql('DELETE FROM im_group_member WHERE group_id IN %s', tuple(self.groups.values()))
        lib.insert('im_group_member', records)
        log(f'群 {len(self.groups)} 个，成员 {len(records)} 人次')

    # ---------- 对话 ----------

    def say(self, key, order, time, user, kind, content, number=None, **more):
        """记下一条消息；content 是字典，要用到其他消息编号的内容写成 later，等写入后再补。"""
        message = types.SimpleNamespace(key=key, order=order, time=time, user=user, kind=kind, content=content, status=0, at=[], receipt=0,
                                        later=None, id=None, number=number or mark(key, order, kind, user))
        vars(message).update(more)
        self.talks.setdefault(key, []).append(message)
        return message

    def read_script(self):
        key, day, order, last = None, None, 0, None
        lines = []  # 当前对话里已经读过的行，引用时往上数
        for text in filter(None, map(str.strip, self.data.CHATS.splitlines())):
            order += 1
            if text.startswith('== '):
                key, lines, last = text[3:], [], None
                if key not in self.data.GROUPS:
                    key = tuple(sorted(key.split()))
                    check(key in self.pairs, f'{key} 不是好友，不能私聊')
            elif text.startswith('['):
                day = self.days.day(text[1:-1])
            elif text.startswith('-- '):
                self.marks[key, text[3:]] = order
            else:
                clock, user, body = text.split(' ', 2)
                time = at(day, clock) + dt.timedelta(seconds=random.Random(f'{key} {order}').randint(1, 56))
                time = max(time, last + dt.timedelta(seconds=4)) if last and time.date() == last.date() else time
                check(not last or time > last, f'{key} 的“{text}”比上一条早')
                if time > self.clock.now:
                    continue
                last = time
                lines.append(self.read_line(key, order, time, user, body, lines))

    def read_line(self, key, order, time, user, body, lines):
        """一行文字变成一条或几条消息。"""
        body, *flags = [part.strip() for part in re.split(r' (?=<(?:撤回|置顶|回执)>)', self.days.fill(body, time.date()))]
        if isinstance(key, str):
            member = self.members[key].get(user)
            check(member and member.join <= time and (not member.quit or member.quit > time), f'{user} 当时不在“{key}”里：{body}')
        special = re.fullmatch(r'<(\S+)(?: (.+))?>', body, re.S)
        if special:
            message = getattr(self, self.SPECIAL[special.group(1)])(key, order, time, user, special.group(2), special.group(1))
        else:
            quoted, _, words = body.partition(' ') if body.startswith('^') else ('', '', body)
            message = self.say(key, order, time, user, self.TEXT, {'content': words})
            if quoted:
                origin = lines[-int(quoted[1:])]
                message.later = lambda: {'content': words, 'quote': {
                    'messageId': origin.id, 'senderId': self.ids[origin.user], 'type': origin.kind,
                    'content': pack({name: value for name, value in origin.content.items() if name != 'quote'})}}
            if isinstance(key, str):
                by_name = {name: user for user, name in self.names.items()}
                message.at = [-1 if name == '所有人' else self.ids[by_name[name]] for name in re.findall(r'@([\u4e00-\u9fff]{2,3})(?=\s|$)', words)]
        for flag in flags:
            self.FLAGS[flag](self, message)
        return message

    def recall(self, message):
        message.status = 2
        self.say(message.key, message.order, message.time + dt.timedelta(seconds=96), message.user, self.RECALL, {},
                 later=lambda: {'messageId': message.id})

    def pin(self, message):
        def content():
            return {'operatorUserId': self.ids[message.user], 'messageId': message.id, 'message': {
                'id': message.id, 'senderId': self.ids[message.user], 'groupId': self.groups[message.key], 'type': message.kind,
                'content': pack(message.content), 'sendTime': lib.ms(message.time), 'atUserIds': message.at, 'receiverUserIds': message.receivers}}
        message.pinned = True
        self.say(message.key, message.order, message.time + dt.timedelta(seconds=41), message.user, self.PIN, {}, later=content)

    FLAGS = {'<撤回>': recall, '<置顶>': pin, '<回执>': lambda self, message: setattr(message, 'receipt', 1)}
    SPECIAL = {'图': 'say_image', '文件': 'say_file', '表情': 'say_face', '名片': 'say_card', '群名片': 'say_card', '素材': 'say_material',
               '转发': 'say_merge', '语音通话': 'say_call', '视频通话': 'say_call', '公告': 'say_notice', '邀请': 'say_invite', '退出': 'say_quit'}

    def say_image(self, key, order, time, user, name, _):
        file, width, height, content = self.data.IMAGES[name]
        content = content()
        url = keep_file(user, file, content, 'im/chat', time)
        return self.say(key, order, time, user, self.IMAGE, {'url': url, 'thumbnailUrl': url, 'width': width, 'height': height, 'size': len(content.encode())})

    def say_file(self, key, order, time, user, name, _):
        content = (document if name.endswith('.docx') else workbook)(self.data.FILES[name])
        url = keep_file(user, name, content, 'im/chat', time)
        kind = 'wordprocessingml.document' if name.endswith('.docx') else 'spreadsheetml.sheet'
        return self.say(key, order, time, user, self.FILE, {
            'url': url, 'name': name, 'size': len(content), 'type': f'application/vnd.openxmlformats-officedocument.{kind}'})

    def say_face(self, key, order, time, user, name, _):
        size = self.data.FACE_SIZE
        return self.say(key, order, time, user, self.FACE, {'url': self.faces[name], 'width': size, 'height': size, 'name': name})

    def say_card(self, key, order, time, user, name, kind):
        if kind == '群名片':
            count = sum(member.join <= time and not member.quit for member in self.members[name].values())
            content = {'targetType': 2, 'targetId': self.groups[name], 'name': name, 'avatar': '', 'memberCount': count}
        else:
            content = {'targetType': 1, 'targetId': self.ids[name], 'name': self.names[name], 'avatar': ''}
        return self.say(key, order, time, user, self.CARD, content)

    def say_material(self, key, order, time, user, name, _):
        return self.say(key, order, time, user, self.MATERIAL, self.materials[name])

    def say_merge(self, key, order, time, user, words, _):
        """合并转发某个群最近几条消息。"""
        name, count = words.rsplit(' ', 1)

        def content():
            found = [m for m in self.talks[name] if m.time < time and m.kind < 200 and not m.status][-int(count):]
            return {'title': f'{name}的聊天记录', 'messages': [{
                'messageId': m.id, 'senderId': self.ids[m.user], 'senderNickname': self.names[m.user], 'senderAvatar': '', 'type': m.kind,
                'content': pack(m.content), 'sendTime': lib.ms(m.time)} for m in found]}
        return self.say(key, order, time, user, self.MERGE, {}, later=content)

    def say_notice(self, key, order, time, user, words, _):
        old, self.notices[key] = self.notices[key], words
        sql('UPDATE im_group SET notice = %s, update_time = %s WHERE id = %s', words, time, self.groups[key])
        return self.say(key, order, time, user, self.NOTICE, {'operatorUserId': self.ids[user], 'oldNotice': old, 'newNotice': words})

    def say_invite(self, key, order, time, user, words, _):
        users = words.split()
        for guest in users:
            self.members[key][guest] = types.SimpleNamespace(join=time, quit=None, role=3, source=2, inviter=user)
        return self.say(key, order, time, user, self.INVITE, {'operatorUserId': self.ids[user], 'memberUserIds': [self.ids[u] for u in users]})

    def say_quit(self, key, order, time, user, _words, _):
        self.members[key][user].quit = time
        return self.say(key, order, time, user, self.QUIT, {'operatorUserId': self.ids[user]})

    def say_call(self, key, order, time, user, words, kind):
        """一次通话：开始、结束两条提示，外加通话记录。接通的写时长，群通话后面跟着被叫，! 开头的没有接。"""
        result, *rest = words.split()
        reason = 1 if ':' in result else self.REASONS[result]
        length = next((part for part in (result, *rest) if ':' in part), None)
        others = [part for part in rest if ':' not in part] if isinstance(key, str) else [name for name in key if name != user]
        seconds = int(length[:-3]) * 60 + int(length[-2:]) if length else None
        accepted = time + dt.timedelta(seconds=7) if length else None
        ended = accepted + dt.timedelta(seconds=seconds) if length else time + dt.timedelta(seconds={2: 9, 3: 21, 4: 60, 5: 1}[reason])
        operator = user if reason in (1, 3, 9) else others[0]
        room, media = mark('room', key, order), 1 if kind == '语音通话' else 2
        about = {'room': room, 'conversationType': 2 if isinstance(key, str) else 1, 'mediaType': media}
        self.say(key, order, time, user, self.CALL_START, {
            **about, 'inviterUserId': self.ids[user], 'inviterNickname': self.names[user], 'inviterAvatar': ''})
        end = {**about, 'endReason': reason, 'operatorUserId': self.ids[operator], 'operatorNickname': self.names[operator], 'operatorAvatar': ''}
        if length:
            end['durationSeconds'] = seconds
        self.calls.append(types.SimpleNamespace(room=room, key=key, media=media, user=user, others=others, reason=reason, start=time, accept=accepted, end=ended))
        return self.say(key, order, ended, user, self.CALL_END, end)

    # ---------- 写入 ----------

    def visible(self, name, time):
        """群消息的接收人：当时在群里的所有人。"""
        return [self.ids[user] for user, member in self.members[name].items()
                if member.join <= time and (not member.quit or member.quit >= time)]

    def save_messages(self):
        self.save_members()
        for group in (True, False):  # 私聊里会转发群消息，所以先写群聊
            found = sorted((m for key, talk in self.talks.items() if isinstance(key, str) == group for m in talk if m.time <= self.clock.now),
                           key=lambda m: (m.time, m.order))
            records = []
            for m in found:
                sender = self.ids[m.user]
                record = {'client_message_id': m.number, 'sender_id': sender, 'type': m.kind, 'content': pack(m.content), 'status': m.status,
                          'send_time': m.time, 'receipt_status': m.receipt, 'create_time': m.time, 'creator': str(sender), 'updater': str(sender)}
                if group:
                    m.receivers = self.visible(m.key, m.time)
                    if sender not in m.receivers:  # 平台管理员封禁群时不在群里
                        m.receivers.append(sender)
                    record.update(group_id=self.groups[m.key], receiver_user_ids=joined(m.receivers), at_user_ids=joined(m.at))
                else:
                    record.update(receiver_id=self.ids[next(user for user in m.key if user != m.user)])
                records.append(record)
            table = 'im_group_message' if group else 'im_private_message'
            for m, number in zip(found, lib.insert(table, records)):
                m.id = number
            changes = []
            for m in found:
                if m.later:
                    m.content = m.later()
                    changes.append(f'UPDATE {table} SET content = {lib.quote(pack(m.content))} WHERE id = {m.id}')
            if group:
                for name, number in self.groups.items():
                    pinned = [m.id for m in self.talks[name] if m.id and getattr(m, 'pinned', False)]
                    if pinned:
                        changes.append(f'UPDATE im_group SET pinned_message_ids = {lib.quote(joined(pinned))} WHERE id = {number}')
            sql(';\n'.join(changes))
            normal = sum(m.kind < 200 for m in found)
            log(f'{"群聊" if group else "私聊"}消息 {normal} 条，另有提示 {len(found) - normal} 条')
        for name, group in self.data.GROUPS.items():  # 让后端丢掉缓存里的旧群资料；解散、封禁的群不能改，等缓存自己过期
            if 'dissolved' not in group and 'banned' not in group:
                api(group['owner'], 'PUT', '/im/group/update', {'id': self.groups[name]})

    def save_calls(self):
        calls = sorted(self.calls, key=lambda call: call.start)
        numbers = lib.insert('im_rtc_call', [{
            'room': c.room, 'conversation_type': 2 if isinstance(c.key, str) else 1, 'media_type': c.media, 'inviter_user_id': self.ids[c.user],
            'group_id': self.groups[c.key] if isinstance(c.key, str) else None, 'status': 30, 'end_reason': c.reason, 'start_time': c.start,
            'accept_time': c.accept, 'end_time': c.end, 'create_time': c.start, 'update_time': c.end, 'creator': str(self.ids[c.user])} for c in calls])
        people = []
        for call, number in zip(calls, numbers):
            def seat(user, role, status, accept, leave):
                people.append({'call_id': number, 'room': call.room, 'user_id': self.ids[user], 'role': role, 'status': status, 'invite_time': call.start,
                               'accept_time': accept, 'leave_time': leave, 'create_time': call.start, 'update_time': leave or call.end,
                               'creator': str(self.ids[call.user])})
            seat(call.user, 1, 50, call.start, call.end)
            for i, other in enumerate(call.others):
                if call.accept and other[0] != '!':
                    seat(other, 2, 50, call.accept + dt.timedelta(seconds=i * 4), call.end - dt.timedelta(seconds=min(i, 5)))
                else:
                    seat(other.lstrip('!'), 2, 30 if call.reason == 2 else 40, None, call.start + dt.timedelta(seconds=60) if call.accept else call.end)
        lib.insert('im_rtc_participant', people)
        log(f'通话记录 {len(calls)} 条，参与 {len(people)} 人次')

    def save_reads(self):
        """已读位置：数据里标了的按标记；其余的人读完了，只有最近十小时的消息会有一部分人没看。"""
        records, places = [], {}
        for key, talk in self.talks.items():
            sent = sorted((m for m in talk if m.id), key=lambda m: m.id)
            for user in self.members[key] if isinstance(key, str) else key:
                seen = [m for m in sent if not isinstance(key, str) or self.ids[user] in m.receivers]
                if (key, user) in self.marks:
                    seen = [m for m in seen if m.order < self.marks[key, user]]
                elif user != 'admin':
                    dice, own = random.Random(f'{key} {user}'), max((i for i, m in enumerate(seen) if m.user == user), default=-1)
                    fresh = [i for i, m in enumerate(seen) if i > own and m.kind < 200 and self.clock.now - m.time < dt.timedelta(hours=10)]
                    if fresh and dice.random() < 0.4:
                        seen = seen[:dice.choice(fresh)]
                if not seen:
                    continue
                places[key, user] = seen[-1].id
                target = self.groups[key] if isinstance(key, str) else self.ids[next(name for name in key if name != user)]
                records.append({'user_id': self.ids[user], 'conversation_type': 2 if isinstance(key, str) else 1, 'target_id': target,
                                'message_id': seen[-1].id, 'read_time': self.clock.past(seen[-1].time + dt.timedelta(minutes=3), 1)})
        self.replace_reads(records)
        done, waiting = [], []
        for key, talk in self.talks.items():
            for m in talk:
                if not m.id or m.kind >= 200:
                    continue
                if isinstance(key, str):
                    if m.receipt:
                        everyone = all(places.get((key, user), 0) >= m.id for user in self.members[key] if self.ids[user] in m.receivers)
                        sql('UPDATE im_group_message SET receipt_status = %s WHERE id = %s', 2 if everyone else 1, m.id)
                else:
                    (done if places.get((key, next(user for user in key if user != m.user)), 0) >= m.id else waiting).append(m.id)
        for status, numbers in ((2, done), (1, waiting)):
            sql('UPDATE im_private_message SET receipt_status = %s WHERE id IN %s', status, tuple(numbers))
        mine = {key: sum(m.kind < 200 and m.user != 'admin' and m.id > places.get((key, 'admin'), 0) and m.status == 0 for m in talk if m.id)
                for key, talk in self.talks.items() if 'admin' in (self.members[key] if isinstance(key, str) else key)}
        log(f'林晓未读 {sum(mine.values())} 条，分布在 {sum(map(bool, mine.values()))} 个对话')


def pack(content):
    return json.dumps(content, ensure_ascii=False, separators=(',', ':'))


def joined(numbers):
    """编号列表按表里的写法存成逗号分隔；没有时是空。"""
    return ','.join(map(str, numbers)) if numbers else None


def padded(row):
    """入群申请没写处理结果的，补成“未处理”。"""
    return (*row, *(None,) * (8 - len(row)))


# ========== 系统消息和日志 ==========

def seed_system(data, clock):
    days = Days(clock)
    save_notices(data, days)
    save_messages(data, days)
    save_logs(data, days)


def page_html(text):
    """正文的简单写法转成网页：# 小标题，- 列表。"""
    parts, bullets = [], []
    for line in [*map(str.strip, text.strip().splitlines()), '']:
        if line.startswith('- '):
            bullets.append(f'<li>{escape(line[2:])}</li>')
            continue
        if bullets:
            parts.append(f'<ul>{"".join(bullets)}</ul>')
            bullets = []
        if line:
            parts.append(f'<h3>{escape(line[2:])}</h3>' if line.startswith('# ') else f'<p>{escape(line)}</p>')
    return ''.join(parts)


def save_notices(data, days):
    """公告按时间先后新增，列表按编号排列；重跑时按标题清理，标题里带日期的只比对日期之前的部分。"""
    notices = sorted(((days.moment(when), *rest) for *rest, when in ((t, k, s, u, b, w) for t, k, s, w, u, b in data.NOTICES)), key=lambda row: row[0])
    titles = ' OR '.join('title ' + (f'LIKE {lib.quote(row[1].split("{")[0] + "%")}' if '{' in row[1] else f'= {lib.quote(row[1])}') for row in notices)
    sql(f'DELETE FROM system_notice WHERE tenant_id = {lib.TENANT_ID} AND ({titles})')
    for moment, title, kind, status, user, body in notices:
        number = api('admin', 'POST', '/system/notice/create', {
            'title': days.fill(title, moment.date()), 'type': kind, 'status': status, 'content': page_html(days.fill(body, moment.date()))})
        lib.backdate('system_notice', number, days.clock.past(moment), by=user)
    log(f'公告 {len(notices)} 条')


def save_messages(data, days):
    codes = tuple(row[0] for row in data.TEMPLATES)
    found = {row['code']: row['id'] for row in rows('SELECT id, code FROM system_notify_template WHERE code IN %s AND deleted = 0', codes)}
    for i, (code, name, kind, sender, content, status, remark) in enumerate(data.TEMPLATES):
        body = {'code': code, 'name': name, 'type': kind, 'nickname': sender, 'content': content, 'status': status, 'remark': remark}
        if code in found:
            api('admin', 'PUT', '/system/notify-template/update', {'id': found[code], **body})
        else:
            found[code] = api('admin', 'POST', '/system/notify-template/create', body)
            lib.backdate('system_notify_template', found[code], days.moment(f'd-{180 - i * 9} 10:{12 + i * 4}'))
    sql('DELETE FROM system_notify_message WHERE template_code IN %s', codes)
    this = days.today.replace(day=1)
    last = this - dt.timedelta(days=1)
    months = {'{last_month}': last, '{month_before}': last.replace(day=1) - dt.timedelta(days=1)}
    templates, records = {row[0]: row for row in data.TEMPLATES}, []
    for when, code, users, params, unread in data.MESSAGES:
        moment = days.moment(when)
        if moment > days.clock.now:
            continue
        params = {key: f'{months[value].year} 年 {months[value].month} 月' if value in months else days.fill(value, moment.date()) for key, value in params.items()}
        _, _, kind, sender, content, *_ = templates[code]
        text = re.sub(r'\{(\w+)\}', lambda m: params[m.group(1)], content)
        for user in ([row['username'] for row in lib.people()] if users == '*' else users.split()):
            read = user not in unread.split()
            seen = days.clock.past(moment + dt.timedelta(minutes=random.Random(f'{code} {user} {when}').randint(3, 230)), 1)
            records.append({'user_id': lib.user_id(user), 'user_type': 2, 'template_id': found[code], 'template_code': code, 'template_nickname': sender,
                            'template_content': text, 'template_type': kind, 'template_params': pack(params), 'read_status': read,
                            'read_time': seen if read else None, 'create_time': moment, 'update_time': seen if read else moment})
    lib.insert('system_notify_message', records)
    sort_by_time('system_notify_message')
    log(f'站内信模板 {len(codes)} 个，站内信 {len(records)} 条')


def device(data, user, phone=False, home=False):
    """每个人固定用同一台电脑、同一部手机：(地址, 浏览器标识)。"""
    dice = random.Random(f'device {user}')
    desk, computer, mobile, network = f'10.20.{dice.randint(3, 5)}.{dice.randint(20, 220)}', dice.choice(data.BROWSERS), dice.choice(data.PHONES), dice.choice(data.HOME_NETWORKS) + str(dice.randint(10, 240))
    return network if home else desk, mobile if phone else computer


def save_logs(data, days):
    clock, people = days.clock, {row['username']: row for row in lib.people()}
    names = {row['id']: name for name, row in people.items()}

    # 账号和角色的日志：补上日常维护，建账号那几条改到入职当天
    sql("DELETE FROM system_operate_log WHERE type LIKE 'SYSTEM %%' AND trace_id LIKE %s", TRACE + '%')
    roles = {row['code']: row['id'] for row in rows('SELECT id, code FROM system_role WHERE tenant_id = %s AND deleted = 0', lib.TENANT_ID)}
    links = {'更新用户': ('PUT', '/admin-api/system/user/update'), '重置用户密码': ('PUT', '/admin-api/system/user/update-password'),
             '更新角色': ('PUT', '/admin-api/system/role/update')}
    records = []
    for when, user, kind, action, target, text in data.OPERATIONS:
        moment = days.moment(when)
        if moment <= clock.now:
            address, agent = device(data, user)
            method, link = links[action]
            records.append({'trace_id': mark('operate', when, target), 'user_id': lib.user_id(user), 'user_type': 2, 'type': f'SYSTEM {kind}',
                            'sub_type': action, 'biz_id': roles[target] if kind == '角色' else lib.user_id(target),
                            'action': text.replace('{mobile}', people[target]['mobile']) if kind == '用户' else text,
                            'request_method': method, 'request_url': link, 'user_ip': address, 'user_agent': agent, 'create_time': moment})
    lib.insert('system_operate_log', records)
    sql("""UPDATE system_operate_log l JOIN system_users u ON u.id = l.biz_id SET l.create_time = u.create_time, l.update_time = u.create_time
           WHERE l.type = 'SYSTEM 用户' AND l.sub_type = '创建用户'""")
    sql("""UPDATE system_operate_log l JOIN system_role r ON r.id = l.biz_id SET l.create_time = r.create_time, l.update_time = r.create_time
           WHERE l.type = 'SYSTEM 角色' AND l.trace_id NOT LIKE %s""", TRACE + '%')

    # 各模块的初始化脚本留下的日志，来源换成操作人平时用的电脑；时间由各模块自己负责
    for number, name in names.items():
        address, agent = device(data, name)
        sql("UPDATE system_operate_log SET user_ip = %s, user_agent = %s WHERE user_id = %s AND (user_agent = %s OR user_agent LIKE 'Python-urllib%%')",
            address, agent, number, lib.AGENT)
    sort_by_time('system_operate_log')

    logins = sorted(login_records(data, clock, people), key=lambda row: row['create_time'])
    sql('DELETE FROM system_login_log WHERE trace_id LIKE %s', TRACE + '%')
    lib.insert('system_login_log', logins)
    sort_by_time('system_login_log')
    requests = request_records(data, clock, logins)
    sql('DELETE FROM infra_api_access_log WHERE trace_id LIKE %s', TRACE + '%')
    lib.insert('infra_api_access_log', requests)
    log(f'操作日志补 {len(records)} 条，登录日志 {len(logins)} 条，接口访问日志 {len(requests)} 条')


def login_records(data, clock, people):
    """最近 30 个工作日的登录：大多在上班前后，偶尔输错密码、在家用手机登录，周末很少。"""
    records = []

    def add(user, moment, kind, result, where):
        if moment <= clock.now:
            known = user in people
            records.append({'log_type': kind, 'trace_id': mark('login', user, moment, kind, result), 'user_id': people[user]['id'] if known else 0,
                            'user_type': 2, 'username': user, 'result': result, 'user_ip': where[0], 'user_agent': where[1], 'create_time': moment,
                            'creator': str(people[user]['id']) if known else None, 'updater': str(people[user]['id']) if known else None})

    first = lib.workdays(30, clock.today)[0]
    for offset in range((clock.today - first).days + 1):
        date = first + dt.timedelta(days=offset)
        for user, person in people.items():
            dice = random.Random(f'login {user} {date}')
            if str(person['joined']) > str(date):
                continue
            if not lib.is_workday(date):
                if dice.random() < 0.05:
                    add(user, at(date, '10:00') + dt.timedelta(seconds=dice.randint(0, 40000)), 100, 0, device(data, user, phone=True, home=True))
                continue
            if dice.random() < 0.62:
                moment = at(date, '08:36') + dt.timedelta(seconds=int(min(abs(dice.gauss(0, 1900)), 7200)))
                if dice.random() < 0.05:
                    add(user, moment - dt.timedelta(seconds=dice.randint(12, 50)), 100, 10, device(data, user))
                add(user, moment, 100, 0, device(data, user))
                if dice.random() < 0.13:
                    add(user, at(date, '18:02') + dt.timedelta(seconds=dice.randint(0, 5400)), 200, 0, device(data, user))
            if dice.random() < 0.07:
                add(user, at(date, '19:40') + dt.timedelta(seconds=dice.randint(0, 9000)), 100, 0, device(data, user, phone=True, home=True))
    for back, user, clock_time in ((26, 'linxiao', '09:02:18'), (11, 'fang.zhou', '08:51:40'), (4, 'zhaohen', '08:44:05')):  # 用户名打错
        add(user, at(lib.workdays(back + 1, clock.today)[0], clock_time[:5]) + dt.timedelta(seconds=int(clock_time[6:])), 100, 10, device(data, user))
    return records


def request_records(data, clock, logins):
    """本地部署没有打开访问日志，这里按最近的登录补一些，让页面有内容可看。"""
    records = []
    for row in [row for row in logins if row['user_id'] and not row['result'] and row['log_type'] == 100][-26:]:
        dice, moment = random.Random(row['trace_id']), row['create_time']
        for i, (link, module, name, method, kind, params) in enumerate(data.REQUESTS):
            if i > 2 and dice.random() < 0.35:
                continue
            moment += dt.timedelta(seconds=dice.randint(0, 2) if i < 5 else dice.randint(20, 400))
            if moment > clock.now:
                break
            expired = dice.random() < 0.02
            records.append({
                'trace_id': mark('request', row['trace_id'], i), 'user_id': row['user_id'], 'user_type': 2, 'application_name': 'office-server',
                'request_method': method, 'request_url': link, 'request_params': params, 'response_body': '', 'user_ip': row['user_ip'],
                'user_agent': row['user_agent'], 'operate_module': module, 'operate_name': name, 'operate_type': kind, 'begin_time': moment,
                'end_time': moment, 'duration': dice.randint(8, 190), 'result_code': 401 if expired else 0, 'result_msg': '账号未登录' if expired else '',
                'create_time': moment, 'creator': str(row['user_id']), 'updater': str(row['user_id'])})
    return records and sorted(records, key=lambda row: row['begin_time'])


def sort_by_time(table):
    """这几张表的页面按编号倒序显示。数据由多个脚本分批写入，所以按时间重新编号；没有别的表引用这些编号。"""
    columns = ', '.join(f'`{name}`' for name in sorted(lib._columns(table) - {'id'}))
    last = one(f'SELECT MAX(id) AS id FROM {table}')['id'] or 0
    broken = one(f'SELECT COUNT(*) AS n FROM (SELECT create_time, LAG(create_time) OVER (ORDER BY id) AS before_time FROM {table}) t WHERE create_time < before_time')['n']
    if broken:
        sql(f'START TRANSACTION; INSERT INTO {table} ({columns}) SELECT {columns} FROM {table} WHERE id <= {last} ORDER BY create_time, id; '
            f'DELETE FROM {table} WHERE id <= {last}; COMMIT')
