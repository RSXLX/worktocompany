"""CRM 与进销存。

先把两年左右的往来排成一条时间线，再按先后顺序调用真实接口重放：线索转化、客户、商机推进、合同审批、
回款、公海、采购、销售、库存都由业务代码产生。接口只会写“现在”，所以重放完再把创建时间、单据编号、
操作日志统一改回当时。

    CRM     高扬、魏然、陆川三位销售和林晓名下的客户，合同走 部门负责人 → 总经理，回款走部门负责人
    进销存  卖给这些客户的考勤机、门禁、看板屏；库存由每一笔出入库推算，不会出现负数

内容在 data/crm_erp.py。重跑时先清空 crm_*、erp_* 表，以及 CRM 的操作日志和审批流程。
新客户的状态、单据的数量累计这些列在库里没有默认值，后端又不赋值，留空会让后续接口报错，
所以新建之后立刻补 0（见 Crm.do_customer、Erp.do_create）。
"""
import collections
import datetime as dt
import importlib.util
import pathlib
import random
import re
import time

import lib
from lib import api, at, check, log, rows, sql, user_id


def load_content():
    path = pathlib.Path(__file__).resolve().parent / 'data/crm_erp.py'
    spec = importlib.util.spec_from_file_location('seed_crm_erp_data', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


D = load_content()

CLUE, CUSTOMER, CONTACT, BUSINESS, CONTRACT, PRODUCT, RECEIVABLE, PLAN = range(1, 9)  # CRM 数据类型
CRM_TABLES = {
    CLUE: 'crm_clue', CUSTOMER: 'crm_customer', CONTACT: 'crm_contact', BUSINESS: 'crm_business',
    CONTRACT: 'crm_contract', PRODUCT: 'crm_product', RECEIVABLE: 'crm_receivable', PLAN: 'crm_receivable_plan',
}
LOG_TYPES = {
    CLUE: 'CRM 线索', CUSTOMER: 'CRM 客户', CONTACT: 'CRM 联系人', BUSINESS: 'CRM 商机', CONTRACT: 'CRM 合同',
    PRODUCT: 'CRM 产品', RECEIVABLE: 'CRM 回款', PLAN: 'CRM 回款计划',
}
FOLLOW_LOGS = {CLUE: '线索跟进', CUSTOMER: '客户跟进', CONTACT: '联系人跟进', BUSINESS: '商机跟进', CONTRACT: '合同跟进'}
PASSED = 20  # 审批通过、已审核
PLATFORMS = ('SUB-LITE', 'SUB-STD', 'SUB-PRO', 'SUB-ENT')  # 主订阅，续约时按它的到期日接着算
PAY_PLANS = {'A': [(100, 7)], 'B': [(50, 5), (50, 60)], 'C': [(40, 5), (40, 45), (20, 120)], 'D': [(30, 5), (60, 40), (10, 180)]}
MODULES = {'MOD-SCH': '排班', 'MOD-RPT': '报表', 'MOD-PAY': '薪酬核算', 'MOD-API': '开放接口'}


def run(ctx):
    clean()
    world = World(ctx.today)
    crm = Crm(world)
    crm.setup()
    crm.plan()
    world.play()
    crm.finish()
    log(crm.summary())
    erp = Erp(world, crm.hardware_orders())
    erp.setup()
    erp.plan()
    world.play()
    erp.finish()
    log(erp.summary())


def clean():
    """清掉上次写入的数据，编号从头开始，这样每次执行后的编号都一样。"""
    tables = [row['t'] for row in rows('''SELECT table_name AS t FROM information_schema.tables
        WHERE table_schema = %s AND (table_name LIKE 'crm\\_%%' OR table_name LIKE 'erp\\_%%')''', lib.DB['name'])]
    processes = rows('''SELECT process_instance_id AS id FROM crm_contract WHERE process_instance_id IS NOT NULL
                        UNION SELECT process_instance_id FROM crm_receivable WHERE process_instance_id IS NOT NULL''')
    steady(lib.drop_process, *[row['id'] for row in processes])
    sql(';'.join(f'DELETE FROM {table} WHERE tenant_id = {lib.TENANT_ID}' for table in tables))
    sql("DELETE FROM system_operate_log WHERE type LIKE 'CRM %'")
    sql(';'.join(f'ALTER TABLE {table} AUTO_INCREMENT = 1' for table in tables))


def steady(action, *args):
    """别的脚本也在审批时，流程表偶尔会死锁；失败的那次已经整体回滚，稍等再来一次。"""
    for wait in (0.5, 1, 2, 4, 0):
        try:
            return action(*args)
        except RuntimeError as error:  # ApiError 也是 RuntimeError
            if not wait or 'Deadlock' not in str(error) and getattr(error, 'code', 0) != 500:
                raise
            time.sleep(wait)


# ---------- 时间线 ----------

class World:
    """时间线：动作先排好，再按先后执行；执行时记下每条记录应有的时间，最后一次改库。"""

    def __init__(self, today):
        real = dt.datetime.now().replace(microsecond=0)
        self.today = today
        self.now = real if real.date() == today else at(today, '18:30')
        self.online = at(lib.next_workday(self.day(420)), '10:00')  # 系统上线日，与基础数据一致
        self.rng = random.Random(40)
        self.steps = []
        self.marks = collections.defaultdict(dict)  # 表 → {编号: [创建时间, 更新时间]}
        self.used = collections.Counter()

    def day(self, ago):
        return self.today - dt.timedelta(days=ago)

    def ago(self, date):
        return (self.today - date).days

    def workday(self, ago):
        """ago 天前的工作日，负数是将来。周日挪到周一，周六和节日挪到前一个工作日，这样先后次序不变。"""
        date = self.day(ago)
        step = 1 if date.weekday() == 6 else -1
        while not lib.is_workday(date):
            date += dt.timedelta(days=step)
        return date

    def phone(self, start):
        """示例手机号：1990000 加四位，从 start 之后依次取。"""
        self.used[start] += 1
        return f'1990000{start + self.used[start]}'

    def setting(self):
        """基础资料的创建时间：上线那天起，一条接一条录入。"""
        self.used['setting'] += 1
        return lib.later(self.online, self.used['setting'] * 3)

    def clock(self):
        """上班时间里的随机时刻，避开午休。"""
        minutes = self.rng.choice([self.rng.randint(9 * 60 + 10, 11 * 60 + 40), self.rng.randint(13 * 60 + 40, 17 * 60 + 30)])
        return f'{minutes // 60:02d}:{minutes % 60:02d}'

    def past(self, ago, clock=None):
        """ago 天前的某个时刻；算出来还没到，就往前退到上一个工作日。"""
        date, clock = self.workday(ago), clock or self.clock()
        while at(date, clock) > self.now:
            date = lib.next_workday(date, -1)
        return at(date, clock)

    def later(self, moment, low, high):
        """moment 之后若干工作分钟；排到了将来就缩短间隔，这样半夜或周末执行，也不会冒出下班后的审批。"""
        minutes = self.rng.randint(low, high)
        while minutes and lib.later(moment, minutes) > self.now:
            minutes //= 2
        return lib.later(moment, minutes) if minutes else moment

    def book(self, moment, action, *args):
        self.steps.append((moment, len(self.steps), action, args))

    def play(self):
        steps, self.steps = sorted(self.steps, key=lambda step: step[:2]), []
        for number, (moment, _, action, args) in enumerate(steps, 1):
            action(moment, *args)
            if number % 500 == 0:
                log(f'已执行 {number}/{len(steps)} 步，到 {moment:%Y-%m-%d}')

    def mark(self, table, number, moment):
        """第一次出现的时间是创建时间，最后一次是更新时间。"""
        times = self.marks[table].setdefault(number, [moment, moment])
        times[1] = max(times[1], moment)

    def write_times(self, extra=None):
        """把记下的时间写进库。extra: {表: {编号: {列: 值}}}，同时要改的其他列。"""
        for table, marks in self.marks.items():
            more = (extra or {}).get(table, {})
            columns = sorted({name for values in more.values() for name in values})
            records = [(number, created, updated, *(more.get(number, {}).get(name) for name in columns))
                       for number, (created, updated) in sorted(marks.items())]
            join_update(table, ['create_time', 'update_time', *columns], records, keep=columns)
        self.marks.clear()


def join_update(table, columns, records, keep=()):
    """按编号批量更新：records 是 [(编号, 值, ...)]。keep 里的列，值为空时保留原来的值。"""
    for start in range(0, len(records), 300):
        batch = records[start:start + 300]
        names = ['id', *(f'v{i}' for i in range(len(columns)))]
        union = ' UNION ALL SELECT '.join(
            ', '.join(f'{lib.quote(value)} AS {name}' if index == 0 else lib.quote(value) for name, value in zip(names, record))
            for index, record in enumerate(batch))
        values = ', '.join(f't.`{column}` = ' + (f'COALESCE(v.{name}, t.`{column}`)' if column in keep else f'v.{name}')
                           for column, name in zip(columns, names[1:]))
        sql(f'UPDATE {table} t JOIN (SELECT {union}) v ON v.id = t.id SET {values}')


def numbers(prefix, marks):
    """按创建日期重新编号：前缀 + 日期 + 当天第几张。marks: {编号: 创建时间}"""
    today, result = collections.Counter(), {}
    for number, moment in sorted(marks.items(), key=lambda item: (item[1], item[0])):
        today[moment.date()] += 1
        result[number] = f'{prefix}{moment:%Y%m%d}{today[moment.date()]:06d}'
    return result


def phrase(now, target):
    """口语里的日期：明天、周四、下周二、1 月 6 日。"""
    if (target - now).days == 1:
        return '明天'
    monday = now - dt.timedelta(days=now.weekday())
    weeks = (target - monday).days // 7
    if weeks in (0, 1):
        return ('', '下')[weeks] + '周' + '一二三四五六日'[target.weekday()]
    return f'{target.month} 月 {target.day} 日'


# ---------- CRM ----------

class Crm:
    def __init__(self, world):
        self.world, self.rng = world, world.rng
        self.logs = []      # [(类型, 编号, 动作, 时间)]，用来改操作日志
        self.last = collections.defaultdict(dict)  # 数据类型 → {编号: 最近跟进时间}
        self.shared = []    # [(数据类型, 编号, 用户编号, 时间)]，后加的团队成员
        self.taken = []     # [(客户编号, 用户编号, 时间)]，领取、分配、转移之后的负责人
        self.pooled = []    # [(客户编号, 原负责人, 现负责人, 时间)]，进出公海
        self.products = {}  # 编码 → {id, name, price, category}
        self.stages = {}    # 商机流程 → (编号, [阶段编号])

    def record(self, kind, number, action, moment):
        """记下一条操作日志应有的时间，同时更新这条数据的时间。"""
        self.logs.append((LOG_TYPES[kind], number, action, moment))
        if kind in CRM_TABLES:
            self.world.mark(CRM_TABLES[kind], number, moment)

    # ---- 配置 ----

    def setup(self):
        """产品、商机阶段、公海规则、合同提醒。拥有客户的上限等数据写完再加，见 finish()。"""
        seller = user_id('luchuan')
        for root, groups in D.PRODUCTS:
            parent = api('luchuan', 'POST', '/crm/product-category/create', {'name': root, 'parentId': 0})
            self.config('crm_product_category', '产品分类', parent, '创建产品分类')
            for name, items in groups:
                category = api('luchuan', 'POST', '/crm/product-category/create', {'name': name, 'parentId': parent})
                self.config('crm_product_category', '产品分类', category, '创建产品分类')
                for code, product, unit, price, _, about in items:
                    # 停售的也先上架，最后再下架，否则老合同选不到
                    number = api('luchuan', 'POST', '/crm/product/create', {
                        'name': product, 'no': code, 'unit': unit, 'price': price, 'status': 1, 'categoryId': category,
                        'description': about, 'ownerUserId': seller})
                    self.products[code] = {'id': number, 'name': product, 'price': price, 'category': category}
                    self.record(PRODUCT, number, '创建产品', self.world.setting())
                    for member in ('gaoyang', 'weiran'):  # 产品列表人人可见，详情要有权限才打得开
                        self.permit('luchuan', PRODUCT, number, user_id(member), 2)
        for key, (name, depts, stages) in D.STAGES.items():
            group = api('luchuan', 'POST', '/crm/business-status/create', {
                'name': name, 'deptIds': [lib.dept_id(dept) for dept in depts],
                'statuses': [{'name': stage, 'percent': percent} for stage, percent in stages]})
            moment = self.world.setting()
            self.world.mark('crm_business_status_type', group, moment)
            found = [row['id'] for row in rows('SELECT id FROM crm_business_status WHERE type_id = %s ORDER BY sort, id', group)]
            check(len(found) == len(stages), f'商机阶段“{name}”没有建全')
            for number in found:
                self.world.mark('crm_business_status', number, moment)
            self.stages[key] = (group, found)
        api('luchuan', 'PUT', '/crm/customer-pool-config/save', {
            'enabled': True, 'contactExpireDays': 30, 'dealExpireDays': 120, 'notifyEnabled': True, 'notifyDays': 7})
        self.config('crm_customer_pool_config', '客户公海规则', None, '创建客户公海规则')
        api('luchuan', 'PUT', '/crm/contract-config/save', {'notifyEnabled': True, 'notifyDays': 30})
        self.config('crm_contract_config', '合同配置', None, '创建合同配置')

    def config(self, table, kind, number, action):
        number, moment = number or lib.one(f'SELECT MAX(id) AS id FROM {table}')['id'], self.world.setting()
        self.world.mark(table, number, moment)
        self.logs.append((f'CRM {kind}', number, action, moment))

    # ---- 排时间线 ----

    def plan(self):
        shares = collections.defaultdict(list)
        for short, member, level, ago in D.SHARES:
            shares[short].append((member, level, ago))
        for customer in D.CUSTOMERS:
            self.schedule(self.story(customer, shares[customer['short']]))
        for row in D.CLUES:
            self.schedule(self.clue_story(row))

    def schedule(self, story):
        """给一组有先后关系的动作定下时间：一定递增，也不会晚于现在。story: [{ago, do, ...}]"""
        world, moment = self.world, None
        story.sort(key=lambda step: -step['ago'])
        for step in story:
            wanted = world.past(step['ago'], step.get('clock'))
            if moment and wanted <= moment:
                wanted = moment + dt.timedelta(minutes=self.rng.randint(8, 25))
                if wanted > world.now:
                    wanted = moment + (world.now - moment) / 2
            moment = step['at'] = wanted.replace(microsecond=0)
        talks = [step for step in story if step['do'] == 'talk']
        for step, after in zip(talks, [*talks[1:], None]):
            self.compose(step, after)
        for step in story:
            world.book(step['at'], getattr(self, 'do_' + step['do']), step)

    def compose(self, step, after):
        """写好一条跟进。下次联系时间就是下一次跟进的日子，文字里提到的日子和它一致。"""
        now, customer, world = step['at'].date(), step['customer'], self.world
        if after:
            date = after['at'].date()
            if (date - now).days > 60:  # 隔得太久时，当时约的是一个月左右
                date = lib.next_workday(now + dt.timedelta(days=self.rng.randint(24, 45)))
        else:
            ahead = customer.get('next', self.rng.randint(2, 12) if customer.get('open') else self.rng.randint(4, 36))
            date = world.day(-ahead)  # 0 是今天，周末也照样联系；负数是已经过了约定的日子
            if ahead and not lib.is_workday(date):
                date = lib.next_workday(date, 1 if ahead > 0 else -1)
            if step.get('target') != CLUE:
                step['target'] = CUSTOMER  # 最近一次跟进要记在客户上，公海规则才看得到
        date = date if date > now else lib.next_workday(now)
        step['next'] = at(date, self.rng.choice(['09:30', '10:00', '10:30', '14:00', '14:30', '15:30', '16:00']))
        people = customer['people']
        used = customer.setdefault('used', set())
        options = [item for item in D.TALKS[step['stage']] if len(people) > 1 or '{另}' not in item[1]]
        chosen = self.rng.choice([item for item in options if item not in used] or options)
        used.add(chosen)
        step['way'], text = chosen
        names = [MODULES[code] for code in re.findall(r'MOD-\w+', step.get('items', ''))]
        words = {'谁': people[0]['name'], '另': people[-1 if len(people) < 3 else 1]['name'], '人数': str(customer['staff']),
                 '模块': '、'.join(names) + ('模块' if len(names) == 1 else '几个模块') if names else '标准功能',
                 '剩余': str(max(3, world.ago(now) - (step.get('x') or {}).get('left', 0))), '下次': phrase(now, date)}
        text = re.sub(r'\{(\d+)~(\d+)\}', lambda m: str(self.rng.randint(int(m[1]), int(m[2]))), text)
        # 日期以数字开头时，和前面的汉字之间空一格
        text = re.sub(r'([\u4e00-\u9fa5])\{下次\}', lambda m: m[1] + ' ' * words['下次'][0].isdigit() + words['下次'], text)
        step['text'] = re.sub(r'\{(\S+?)\}', lambda m: words[m[1]], text)

    def story(self, c, shares):
        """一家客户从建立到今天的全部动作：[{ago: 几天前, do: 动作, ...}]"""
        rng, owner, steps = self.rng, c['owner'], []
        writer = 'luchuan' if owner == 'admin' else owner  # 林晓只维护客户，合同和回款由销售部代为录入
        signed = sorted((x for x in c['deals'] if 'state' not in x), key=lambda x: -x['day'])
        c['open'] = not signed

        def add(ago, do, **more):
            steps.append({'ago': ago, 'do': do, 'customer': c, 'user': owner, **more})

        def say(ago, stage, x=None, **more):
            add(ago, 'talk', stage=stage, x=x, items=(x or {}).get('items', ''), **more)

        def contact(ago, index, **more):
            if index < len(c['people']):
                add(ago, 'contact', person=c['people'][index], **more)

        # 建立客户；有前任负责人的，先演完前任那一段
        base, first = c['born'], (c.get('before') or c.get('moved') or (owner,))[0]
        if 'clue' in c:
            add(base + c['clue'], 'clue', user=first)
            say(base + c['clue'] - 1, 'clue', target=CLUE, user=first)
        add(base, 'customer', user=first)
        if 'before' in c:
            _, put, base, how = c['before']
            say(c['born'], 'first', user=first)
            say(c['born'] - (c['born'] - put) * 2 // 5, 'need', user=first)
            say(put + 13, 'silent', user=first)
            say(put + 5, 'silent', user=first)
            add(put, 'put', user=first)
            add(base, 'take', how=how)
            contact(base, 0)
            say(base, 'first')
        elif 'moved' in c:
            base = c['moved'][1]
            contact(c['born'], 0, user=first)
            say(c['born'], 'first', user=first)
            say((c['born'] + base) // 2, 'need', user=first)
            add(base, 'move', user=first)
            say(base - 1, 'need')
        else:
            contact(base, 0)
            if not c.get('quiet'):
                say(base, 'first')
        contact(max(base - 6, 1) if base > 1 else base, 1)

        # 成交的合同。left 是主订阅的到期日，同样用距今几天表示
        left = 0
        for index, x in enumerate(signed):
            x.update(customer=c, writer=writer, left=left)
            asked, pushed = ('renew', 'renew2') if self.is_main(x) else ('grow', 'grow2')
            if x['kind'] == 'sale':
                span = base - x['day']
                add(base - span * 15 // 100, 'business', x=x)
                for step, (stage, share) in enumerate((('need', 15), ('demo', 40), ('quote', 64), ('nego', 85)), 1):
                    say(base - span * share // 100, stage, x)
                    add(base - span * share // 100, 'stage', x=x, step=step)
            elif x['kind'] == 'renew':
                add(x['day'] + 26, 'business', x=x)
                say(x['day'] + 26, asked, x)
                say(x['day'] + 11, pushed, x)
                add(x['day'] + 11, 'stage', x=x, step=1)
                add(x['day'] + 3, 'stage', x=x, step=2)
            else:
                say(x['day'] + 9, 'service', x)
            old = x['day'] + 2 >= self.world.ago(self.world.online.date())  # 上线之前的合同，上线那周集中补录
            entered = self.world.ago(self.world.online.date()) - rng.randint(1, 3)
            # 合同提前两天录入，走完审批正好签约；谈得快的，谈妥当天就录
            ready = min(x['day'] + 2, base - (base - x['day']) * 85 // 100) if x['kind'] == 'sale' else x['day'] + 2
            add(entered if old else ready, 'contract', x=x, old=old)
            say(x['day'], 'sign', x)
            add(x['day'], 'won', x=x, first=index == 0)
            self.plan_money(add, x, old, entered)
            # 售后回访，直到下一笔合同开始谈
            following = signed[index + 1]['day'] + 34 if index + 1 < len(signed) else 14
            ago = x['day'] - 22
            while ago > following:
                say(ago, 'service', x)
                ago -= rng.randint(46, 72)
            if index == 0:
                contact(max(x['day'] - 20, 2), 2)
            if self.is_main(x):
                left = left - 365 if index and left < x['day'] else x['day'] - 364
        # 没有走完审批的合同
        for x in (x for x in c['deals'] if 'state' in x):
            x.update(customer=c, writer=writer, left=left)
            if x['kind'] == 'renew':
                add(x['day'] + 26, 'business', x=x)
                say(x['day'] + 26, 'renew', x)
                say(x['day'] + 10, 'renew2', x)
                add(x['day'] + 10, 'stage', x=x, step=1)
                add(x['day'] + 5, 'stage', x=x, step=2)
            entered = {'draft': 2, 'wait1': 1, 'wait2': 1}.get(x['state'], x['day'] + 1)
            add(entered, 'contract', x=x, old=False)
        # 还在谈或者已经丢掉的商机
        for x in c['opens']:
            x.update(customer=c, left=left)
            self.plan_chance(add, say, c, x)
        # 收尾：最近一次联系、锁定、放入公海、共享给同事
        if 'pool' in c:
            if not c['opens']:
                say(base - max(9, (base - c['pool']) // 4), 'need')
            say(c['pool'] + 9, 'silent')
            say(c['pool'] + 3, 'silent')
            add(c['pool'], 'put')
        elif not c.get('quiet'):
            newest = min(step['ago'] for step in steps if step['do'] == 'talk')
            latest = min(c.get('last', rng.randint(3, 36 if signed else 20)), newest)
            if newest - latest >= 1:
                say(latest, 'service' if signed else 'need')
            if not signed:
                self.fill_gaps(say, [step for step in steps if step['do'] == 'talk' and step['ago'] <= base])
        if signed and c['level'] == 1:
            say(rng.randint(12, max(13, base - 30)), 'person', target=CONTACT)
        if 'lock' in c:
            add(c['lock'], 'lock')
        for member, level, ago in shares:
            add(ago, 'share', member=member, level=level)
        return steps

    def plan_chance(self, add, say, c, x):
        add(x['day'], 'business', x=x)
        lost = 'end' in x
        final = x['end'][1] + 8 if lost else c.get('last', min(x['day'], 5))
        stages = ['renew'] + ['renew2'] * x['stage'] if x['kind'] == 'renew' else ['need', 'demo', 'quote', 'nego'][:x['stage']]
        for index, stage in enumerate(stages):
            ago = x['day'] - (x['day'] - final) * index // max(1, len(stages) - 1)
            say(ago, stage, x)
            step = index if x['kind'] == 'renew' else index + 1
            if step:
                add(ago, 'stage', x=x, step=step)
        if lost:
            say(x['end'][1], 'lost', x)
            add(x['end'][1], 'lost', x=x, result=x['end'][0])

    def fill_gaps(self, say, talks):
        """没成交的客户超过 30 天不跟进会掉进公海，中间空得太久就补几次联系，谈的还是上一次的阶段。"""
        talks.sort(key=lambda step: -step['ago'])
        for step, after in zip(talks, talks[1:]):
            ago = step['ago']
            while ago - after['ago'] > 27:
                ago -= self.rng.randint(18, 25)
                if ago - after['ago'] > 5:
                    say(ago, 'need' if step['stage'] == 'first' else step['stage'], step['x'])

    def is_main(self, x):
        return any(code in PLATFORMS for code, _ in self.items(x))

    def plan_money(self, add, x, old, entered):
        """回款计划和到账。晚付几天是常事；owe 里的期次一直没付。"""
        world, signed = self.world, self.world.workday(x['day'])
        x['total'], x['plans'] = self.amount(x), []
        left = x['total']
        shares = PAY_PLANS[x['pay']]
        add(entered if old else x['day'], 'plans', x=x)
        for index, (percent, offset) in enumerate(shares, 1):
            due = signed + dt.timedelta(days=offset)
            due = due if lib.is_workday(due) else lib.next_workday(due)
            price = left if index == len(shares) else round(x['total'] * percent / 100, 2)
            left = round(left - price, 2)
            x['plans'].append({'price': price, 'due': due})
            paid = due + dt.timedelta(days=self.rng.randint(-3, 9))
            paid = paid if lib.is_workday(paid) else lib.next_workday(paid, -1)
            ago = world.ago(max(paid, lib.next_workday(signed)))
            if index in x.get('checking', ()):
                add(1, 'money', x=x, index=index, state='wait1')
            elif index not in x.get('owe', ()) and ago >= 2:
                add(min(ago, entered) if old else ago, 'money', x=x, index=index, old=old and ago > entered, paid=ago)
        for state, ago, percent, note in x.get('tried', ()):
            add(ago, 'money', x=x, state=state, price=round(x['total'] * percent / 100, 2), note=note)

    def items(self, x):
        for part in x['items'].split():
            code, _, count = part.partition('*')
            yield code, int(count or 1)

    def amount(self, x):
        total = sum(self.products[code]['price'] * count for code, count in self.items(x))
        return round(total - round(total * x['off'] / 100, 2), 2)

    def clue_story(self, row):
        name, area, industry, level, source, owner, born, last, ahead, person, about = row
        c = {'name': name, 'area': area, 'industry': D.INDUSTRY[industry], 'level': D.LEVEL[level], 'source': D.SOURCE[source],
             'about': about, 'next': ahead, 'staff': 0, 'people': [{'name': person}], 'address': '', 'code': None}
        steps = [{'ago': born, 'do': 'clue', 'customer': c, 'user': owner, 'quiet': last is None}]
        if last is not None:
            for ago in sorted({born - 1, last}, reverse=True):
                steps.append({'ago': ago, 'do': 'talk', 'stage': 'clue', 'target': CLUE, 'clue_row': True, 'customer': c,
                              'user': owner})
        for shared, member, level, ago in D.CLUE_SHARES:
            if shared == name:
                steps.append({'ago': ago, 'do': 'share', 'customer': c, 'user': owner, 'member': member, 'level': level,
                              'kind': CLUE})
        return steps

    # ---- 动作：线索、客户、联系人 ----

    def base_body(self, c):
        """线索和客户共有的字段。"""
        body = {'name': c['name'], 'areaId': c['area'], 'detailAddress': c['address'], 'industryId': c['industry'],
                'level': c['level'], 'source': c['source'], 'mobile': self.world.phone(2000), 'remark': c['about']}
        if c['code']:
            body['email'] = f'{c["code"]}@example.com'
        return body

    def planned(self, step):
        """建好还没跟进的，新建时就填下次联系时间。"""
        if step.get('quiet') or step['customer'].get('quiet'):
            ahead = step['customer']['next']
            date = self.world.workday(-ahead) if ahead else self.world.today
            return at(date, self.rng.choice(['10:00', '14:30', '16:00']))
        return None

    def do_clue(self, moment, step):
        c, user = step['customer'], step['user']
        body = {**self.base_body(c), 'ownerUserId': user_id(user), 'contactNextTime': self.planned(step)}
        if 'letters' not in c['people'][0]:
            body['remark'] = f'{c["people"][0]["name"]}，{c["about"]}'
        c['clue_id'] = api(user, 'POST', '/crm/clue/create', body)
        self.record(CLUE, c['clue_id'], '创建线索', moment)

    def do_customer(self, moment, step):
        c, user = step['customer'], step['user']
        if 'clue_id' in c:
            api(user, 'PUT', '/crm/clue/transform', params={'id': c['clue_id']})
            c['id'] = lib.one('SELECT customer_id AS id FROM crm_clue WHERE id = %s', c['clue_id'])['id']
            self.record(CLUE, c['clue_id'], '线索转化为客户', moment)
            # 转化时会把线索的跟进记录复制给客户，时间沿用原来的
            for row in rows('SELECT id FROM crm_follow_up_record WHERE biz_type = %s AND biz_id = %s ORDER BY id', CUSTOMER, c['id']):
                self.world.mark('crm_follow_up_record', row['id'], self.last[CLUE][c['clue_id']])
        else:
            c['id'] = api(user, 'POST', '/crm/customer/create', {
                **self.base_body(c), 'ownerUserId': user_id(user), 'contactNextTime': self.planned(step)})
        self.record(CUSTOMER, c['id'], '创建客户', moment)
        # 这三列没有默认值，留空时客户列表、锁定、放入公海都会报错
        sql('''UPDATE crm_customer SET follow_up_status = COALESCE(follow_up_status, 0),
               lock_status = COALESCE(lock_status, 0), deal_status = COALESCE(deal_status, 0) WHERE id = %s''', c['id'])
        c['owned'] = moment

    def do_contact(self, moment, step):
        c, person, user = step['customer'], step['person'], step['user']
        phone = person['phone'] = self.world.phone(2200)
        first = person is c['people'][0]
        person['id'] = api(user, 'POST', '/crm/contact/create', {
            'name': person['name'], 'customerId': c['id'], 'ownerUserId': user_id(user), 'mobile': phone,
            'email': f'{person["letters"]}@example.com', 'wechat': person['letters'] + phone[-4:], 'sex': person['sex'],
            'master': first, 'post': person['post'], 'areaId': c['area'], 'detailAddress': c['address'],
            'parentId': None if first else c['people'][0].get('id'),
            'remark': None if first else self.rng.choice(['日常使用的对接人', '参与选型，意见会被采纳', '负责对接实施', None])})
        self.record(CONTACT, person['id'], '创建联系人', moment)
        live = c.get('live')
        if live and not first:
            api(user, 'POST', '/crm/contact/create-business-list', {'contactId': person['id'], 'businessIds': [live]})

    def do_talk(self, moment, step):
        c, x = step['customer'], step.get('x') or {}
        known = [person['id'] for person in c['people'] if person.get('id')]
        business = c.get('live')
        if x and x.get('business') != business or step['stage'] in ('service', 'person'):
            business = None  # 只关联正在谈的商机，售后回访不关联
        kind = step.get('target') or self.pick_target(step, x, business)
        number = {CLUE: c.get('clue_id'), CUSTOMER: c.get('id'), CONTACT: self.rng.choice(known or [None]), BUSINESS: business,
                  CONTRACT: x.get('id')}[kind]
        contacts = known[:2] if '和' in step['text'][:12] else known[:1]
        record = api(step['user'], 'POST', '/crm/follow-up-record/create', {
            'bizType': kind, 'bizId': number, 'type': step['way'], 'content': step['text'], 'nextTime': step['next'],
            'businessIds': [business] if business and kind == CUSTOMER else [],
            'contactIds': contacts if kind in (CUSTOMER, BUSINESS) else [], 'picUrls': [], 'fileUrls': []})
        self.world.mark('crm_follow_up_record', record, moment)
        self.record(kind, number, FOLLOW_LOGS[kind], moment)
        self.last[kind][number] = moment

    def pick_target(self, step, x, business):
        """大多记在客户上；谈单阶段的一部分记在商机上，签约和售后的一部分记在合同上。"""
        if business and step['stage'] in ('demo', 'quote', 'nego') and self.rng.random() < 0.35:
            return BUSINESS
        if x.get('id') and step['stage'] in ('sign', 'service') and self.rng.random() < 0.3:
            return CONTRACT
        return CUSTOMER

    def do_put(self, moment, step):
        c, user = step['customer'], step['user']
        api(user, 'PUT', '/crm/customer/put-pool', params={'id': c['id']})
        self.record(CUSTOMER, c['id'], '客户放入公海', moment)
        self.pooled.append((c['id'], user_id(user), None, moment))
        for person in c['people']:
            if person.get('id'):
                self.record(CONTACT, person['id'], '更新联系人负责人', moment)

    def do_take(self, moment, step):
        c, owner = step['customer'], step['user']
        if step['how'] == '领取':
            api(owner, 'PUT', '/crm/customer/receive', params={'ids': c['id']})
            self.record(CUSTOMER, c['id'], '领取客户', moment)
        else:
            api('luchuan', 'PUT', '/crm/customer/distribute', {'ids': [c['id']], 'ownerUserId': user_id(owner)})
            self.record(CUSTOMER, c['id'], '分配客户', moment)
        self.pooled.append((c['id'], None, user_id(owner), moment))
        self.taken.append((c['id'], user_id(owner), moment))
        c['owned'] = moment

    def do_move(self, moment, step):
        """转移给新的负责人，联系人一起转，原负责人保留只读。"""
        c = step['customer']
        api(step['user'], 'PUT', '/crm/customer/transfer', {
            'id': c['id'], 'newOwnerUserId': user_id(c['owner']), 'oldOwnerPermissionLevel': 2, 'toBizTypes': [CONTACT]})
        self.record(CUSTOMER, c['id'], '转移客户', moment)
        for person in c['people']:
            if person.get('id'):
                self.record(CONTACT, person['id'], '转移联系人', moment)
        self.taken.append((c['id'], user_id(c['owner']), moment))
        c['owned'] = moment

    def do_lock(self, moment, step):
        c = step['customer']
        api(step['user'], 'PUT', '/crm/customer/lock', {'id': c['id'], 'lockStatus': True})
        self.record(CUSTOMER, c['id'], '锁定客户', moment)

    def do_share(self, moment, step):
        """加团队成员，客户名下的联系人、商机、合同一起加。

        接口自带的“同时添加至”会把不同数据的类型和编号交叉比较，误报“已有权限”，所以一条一条加。
        """
        c, member = step['customer'], user_id(step['member'])
        targets = [(CLUE, c['clue_id'])] if step.get('kind') == CLUE else [(CUSTOMER, c['id'])]
        if targets[0][0] == CUSTOMER:
            targets += [(CONTACT, person['id']) for person in c['people'] if person.get('id')]
            for x in c['deals'] + c['opens']:
                targets += [(kind, x[key]) for kind, key in ((BUSINESS, 'business'), (CONTRACT, 'id')) if x.get(key)]
        for kind, number in targets:
            self.permit(step['user'], kind, number, member, step['level'])
            self.shared.append((kind, number, member, moment))

    def permit(self, owner, kind, number, member, level):
        api(owner, 'POST', '/crm/permission/create', {
            'userId': member, 'bizType': kind, 'bizId': number, 'level': level, 'toBizTypes': []})

    # ---- 动作：商机、合同、回款 ----

    def lines(self, x, price):
        return [{'productId': self.products[code]['id'], 'productPrice': self.products[code]['price'],
                 price: self.products[code]['price'], 'count': count} for code, count in self.items(x)]

    def do_business(self, moment, step):
        c, x = step['customer'], step['x']
        due = self.world.workday(x['day'] if 'stage' not in x else -x['due'] if 'end' not in x else x['end'][1])
        x['business'] = c['live'] = api(step['user'], 'POST', '/crm/business/create', {
            'name': c['short'] + x['title'], 'customerId': c['id'], 'ownerUserId': user_id(step['user']),
            'statusTypeId': self.stages[x['kind']][0], 'discountPercent': x['off'], 'dealTime': at(due, '00:00'),
            'contactId': c['people'][0].get('id'), 'remark': self.rng.choice(D.BUSINESS_NOTES), 'products': self.lines(x, 'businessPrice')})
        self.record(BUSINESS, x['business'], '创建商机', moment)

    def do_stage(self, moment, step):
        x = step['x']
        api(step['user'], 'PUT', '/crm/business/update-status', {
            'id': x['business'], 'statusId': self.stages[x['kind']][1][step['step']]})
        self.record(BUSINESS, x['business'], '更新商机状态', moment)

    def end_business(self, moment, step, result):
        x = step['x']
        api(step['user'], 'PUT', '/crm/business/update-status', {'id': x['business'], 'endStatus': result})
        self.record(BUSINESS, x['business'], '更新商机状态', moment)
        if step['customer'].get('live') == x['business']:
            step['customer']['live'] = None

    def do_lost(self, moment, step):
        self.end_business(moment, step, step['result'])

    def do_won(self, moment, step):
        """签约当天：商机赢单，第一笔合同把客户改成已成交。"""
        c = step['customer']
        if step['x'].get('business'):
            self.end_business(moment, step, 1)
        if step['first']:
            api(step['user'], 'PUT', '/crm/customer/update-deal-status', params={'id': c['id'], 'dealStatus': 'true'})
            self.record(CUSTOMER, c['id'], '更新客户成交状态', moment)

    def do_contract(self, moment, step):
        c, x, writer = step['customer'], step['x'], step['x']['writer']
        signed, state = self.world.workday(x['day']), x.get('state')
        starts, ends = self.period(c, x, signed)
        x['id'] = api(writer, 'POST', '/crm/contract/create', {
            'name': f'{c["short"]}{x["title"]}合同', 'customerId': c['id'],
            'businessId': x.get('business') or (c.get('live') if state else None),
            'ownerUserId': user_id(c['owner']), 'orderDate': at(signed, '00:00'), 'startTime': at(starts, '00:00'),
            'endTime': at(ends, '00:00'), 'discountPercent': x['off'], 'signContactId': c['people'][0].get('id'),
            'signUserId': user_id(c['owner']), 'products': self.lines(x, 'contractPrice'),
            'remark': '上线前签订，补录存档' if step['old'] else self.rng.choice(
                ['开票类型：增值税专用发票', '验收标准：连续两周出勤核算无误', '付款节点见回款计划', '实施从签约后第二周开始', None])})
        self.record(CONTRACT, x['id'], '创建合同', moment)
        if state != 'draft':
            notes = D.CONTRACT_NOTES['history'] if step['old'] else None
            self.submit('contract', CONTRACT, x['id'], writer, moment + dt.timedelta(minutes=self.rng.randint(3, 9)), state,
                        x.get('note'), notes)

    def period(self, c, x, signed):
        """合同起止日期：续约接着上一年，扩容和模块跟着主订阅一起到期，其余从签约日算一年。"""
        codes, previous = [code for code, _ in self.items(x)], c.get('ends')
        main = self.is_main(x)
        running = previous if previous and previous > signed + dt.timedelta(days=30 if not main else 0) else None
        if main and x['kind'] == 'renew' and running:
            signed = running + dt.timedelta(days=1)
        ends = signed + dt.timedelta(days=364)
        if running and not main and any(code[:3] in ('SUB', 'MOD') for code in codes):
            ends = running
        if main and 'state' not in x:
            c['ends'] = ends
        return signed, ends

    def do_plans(self, moment, step):
        x, writer = step['x'], step['x']['writer']
        for plan in x['plans']:
            plan['id'] = api(writer, 'POST', '/crm/receivable-plan/create', {
                'contractId': x['id'], 'ownerUserId': user_id(step['customer']['owner']), 'returnTime': at(plan['due'], '00:00'),
                'returnType': 1 if step['customer']['industry'] == D.INDUSTRY['政府'] else 4, 'price': plan['price'], 'remindDays': 7,
                'remark': None if len(x['plans']) == 1 else ('首付款', '二期款', '尾款')[min(x['plans'].index(plan), 2)]})
            self.record(PLAN, plan['id'], '创建回款计划', moment)

    def do_money(self, moment, step):
        """登记到账并提交审批。没有对上计划的单独登记。"""
        x, writer, state = step['x'], step['x']['writer'], step.get('state')
        plan = x['plans'][step['index'] - 1] if 'index' in step else None
        paid = self.world.day(step['paid']) if 'paid' in step else moment.date()
        number = api(writer, 'POST', '/crm/receivable/create', {
            'contractId': x['id'], 'planId': plan and plan['id'], 'ownerUserId': user_id(step['customer']['owner']),
            'returnType': 1 if step['customer']['industry'] == D.INDUSTRY['政府'] else self.rng.choice([4, 4, 5]),
            'price': plan['price'] if plan else step['price'], 'returnTime': at(paid, '00:00'),
            'remark': '上线前已到账，补录' if step.get('old') else self.rng.choice(['对公转账，回单已存档', '到账金额与计划一致', None, None])})
        self.record(RECEIVABLE, number, '创建回款', moment)
        if plan:
            self.world.mark('crm_receivable_plan', plan['id'], moment)
        if state != 'draft':
            notes = D.CONTRACT_NOTES['history'] if step.get('old') else D.MONEY_NOTES
            self.submit('receivable', RECEIVABLE, number, writer, moment + dt.timedelta(minutes=self.rng.randint(2, 6)), state,
                        step.get('note'), notes)

    def submit(self, path, kind, number, user, moment, state, note, notes):
        """提交审批，并停在 state 要求的那一步；流程的时间一起改到当时。"""
        moment = min(moment, self.world.now)
        steady(api, user, 'PUT', f'/crm/{path}/submit', None, {'id': number})
        self.record(kind, number, '提交合同审批' if kind == CONTRACT else '提交回款审批', moment)
        process = lib.one(f'SELECT process_instance_id AS id FROM {CRM_TABLES[kind]} WHERE id = %s', number)['id']
        finished = []
        limit = {'wait1': 0, 'wait2': 1, 'reject1': 0, 'reject2': 1, 'cancel': 0}.get(state, 9)
        while len(finished) < limit:
            pending = lib.tasks(process)
            if not pending:
                break
            words = notes or D.CONTRACT_NOTES['manager' if pending[0]['username'] == 'chenyu' else 'leader']
            steady(api, pending[0]['username'], 'PUT', '/bpm/task/approve', {'id': pending[0]['id'], 'reason': self.rng.choice(words)})
            finished.append(self.world.later(finished[-1] if finished else moment, 20, 170))
        if state in ('reject1', 'reject2'):
            steady(lib.reject, process, note)
            finished.append(self.world.later(finished[-1] if finished else moment, 40, 200))
        elif state == 'cancel':
            steady(api, user, 'DELETE', '/bpm/process-instance/cancel-by-start-user', {'id': process, 'reason': note}, {})
            finished.append(self.world.later(moment, 60, 200))
        steady(lib.retime_process, process, moment, *finished)
        self.world.mark(CRM_TABLES[kind], number, finished[-1] if finished else moment)

    # ---- 收尾 ----

    def finish(self):
        """规则和目标，然后把时间、编号、日志改回当时。"""
        self.limits()
        self.retire_products()
        marks = {kind: {number: times[0] for number, times in self.world.marks[CRM_TABLES[kind]].items()}
                 for kind in (CONTRACT, RECEIVABLE)}
        codes = {CONTRACT: numbers('HT', marks[CONTRACT]), RECEIVABLE: numbers('HK', marks[RECEIVABLE])}
        self.write_logs(codes[RECEIVABLE])
        extra = collections.defaultdict(lambda: collections.defaultdict(dict))
        for kind, values in codes.items():
            for number, code in values.items():
                extra[CRM_TABLES[kind]][number]['no'] = code
        for kind, values in self.last.items():
            for number, moment in values.items():
                extra[CRM_TABLES[kind]][number]['contact_last_time'] = moment
        for c in D.CUSTOMERS:
            extra['crm_customer'][c['id']]['owner_time'] = c['owned']
        self.world.write_times(extra)
        self.write_children()
        self.targets()

    def limits(self):
        """客户上限。先建客户再加上限，否则重放历史时会被拦下。"""
        for kind, users, depts, count, dealt in (
                (1, ['gaoyang', 'weiran'], [], 40, False), (1, ['luchuan'], [], 30, False), (1, [], ['客户成功部'], 20, True),
                (2, [], ['销售部'], 5, None)):
            number = api('luchuan', 'POST', '/crm/customer-limit-config/create', {
                'type': kind, 'userIds': [user_id(name) for name in users], 'deptIds': [lib.dept_id(name) for name in depts],
                'maxCount': count, 'dealCountEnabled': dealt})
            self.config('crm_customer_limit_config', '客户限制配置', number, '创建客户限制配置')

    def retire_products(self):
        """停售的产品下架，时间在上线之后三个月。"""
        moment = at(lib.next_workday(self.world.online.date() + dt.timedelta(days=90)), '15:20')
        for _, groups in D.PRODUCTS:
            for _, items in groups:
                for code, name, unit, price, selling, about in items:
                    if not selling:
                        item = self.products[code]
                        api('luchuan', 'PUT', '/crm/product/update', {
                            'id': item['id'], 'name': name, 'no': code, 'unit': unit, 'price': price, 'status': 0,
                            'categoryId': item['category'], 'description': about, 'ownerUserId': user_id('luchuan')})
                        self.record(PRODUCT, item['id'], '更新产品', moment)

    def write_logs(self, receivable_codes):
        """操作日志是异步写入的，等它写完，再按 数据 + 动作 对上时间。"""
        wanted = collections.defaultdict(list)
        for kind, number, action, moment in self.logs:
            wanted[kind, action, number].append(moment)
        found, idle = [], 0
        while len(found) < len(self.logs) and idle < 6:
            before = len(found)
            found = rows("SELECT id, type, sub_type, biz_id FROM system_operate_log WHERE type LIKE 'CRM %' ORDER BY id")
            idle = idle + 1 if len(found) == before else 0
            time.sleep(0.3)
        changes = []
        for row in found:
            moments = wanted[row['type'], row['sub_type'], row['biz_id']]
            check(moments, f'多出来的操作日志：{row}')
            moments.sort()
            changes.append((row['id'], moments.pop(0)))
        lost = [key for key, moments in wanted.items() if moments and key[0] != 'CRM 合同配置']  # 合同配置的日志后端写不进去
        check(not lost, f'少了操作日志：{lost[:5]}')
        join_update('system_operate_log', ['create_time'], changes)
        # 日志里提到的回款编号也要换成新的
        old = {row['id']: row['no'] for row in rows('SELECT id, no FROM crm_receivable')}
        texts = rows("SELECT id, biz_id, action FROM system_operate_log WHERE type = 'CRM 回款' AND action LIKE '%HK%'")
        join_update('system_operate_log', ['action'], [
            (row['id'], row['action'].replace(old[row['biz_id']], receivable_codes[row['biz_id']])) for row in texts])
        sql("UPDATE system_operate_log SET update_time = create_time WHERE type LIKE 'CRM %'")

    def write_children(self):
        """明细、权限、负责人变更记录的时间，跟着主记录走。"""
        for child, parent, key in (('crm_business_product', 'crm_business', 'business_id'),
                                   ('crm_contract_product', 'crm_contract', 'contract_id'),
                                   ('crm_contact_business', 'crm_business', 'business_id')):
            sql(f'''UPDATE {child} c JOIN {parent} p ON p.id = c.{key}
                    SET c.create_time = p.create_time, c.update_time = p.create_time''')
        for kind, table in CRM_TABLES.items():
            sql(f'''UPDATE crm_permission p JOIN {table} d ON d.id = p.biz_id AND p.biz_type = {kind}
                    SET p.create_time = d.create_time, p.update_time = d.create_time''')
        for number, user, moment in self.taken:
            sql('''UPDATE crm_permission p LEFT JOIN crm_contact c ON p.biz_type = 3 AND c.id = p.biz_id
                   SET p.create_time = GREATEST(p.create_time, %s), p.update_time = p.create_time
                   WHERE p.user_id = %s AND (p.biz_type = 2 AND p.biz_id = %s OR c.customer_id = %s)''', moment, user, number, number)
        for kind, number, user, moment in self.shared:
            sql('UPDATE crm_permission SET create_time = %s, update_time = %s WHERE biz_type = %s AND biz_id = %s AND user_id = %s',
                moment, moment, kind, number, user)
        records = rows('SELECT id, biz_id, pre_owner_user_id AS pre, post_owner_user_id AS post FROM crm_owner_record ORDER BY id')
        check(len(records) == len(self.pooled), '负责人变更记录的条数不对')
        changes = []
        for row in records:
            match = next(item for item in self.pooled if item[:3] == (row['biz_id'], row['pre'], row['post']))
            self.pooled.remove(match)
            changes.append((row['id'], match[3], match[3]))
        join_update('crm_owner_record', ['create_time', 'update_time'], changes)

    def targets(self):
        """今年和去年的合同、回款目标：按季节分到每个月，全年完成率落在九成到一成一五之间。"""
        weights = [0.055, 0.045, 0.075, 0.075, 0.08, 0.085, 0.085, 0.09, 0.09, 0.1, 0.11, 0.11]
        months = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december']
        factors = {'gaoyang': 0.97, 'weiran': 1.08, 'luchuan': 1.02}
        year = self.world.today.year
        for current in (year - 1, year):
            for kind, table, price, date in ((CONTRACT, 'crm_contract', 'total_price', 'order_date'),
                                             (RECEIVABLE, 'crm_receivable', 'price', 'return_time')):
                actual = {row['user']: float(row['total']) for row in rows(
                    f'''SELECT owner_user_id AS user, SUM({price}) AS total FROM {table}
                        WHERE audit_status = 20 AND YEAR({date}) = %s GROUP BY owner_user_id''', current)}
                team = [0] * 12
                for name, factor in factors.items():
                    goals = [round(actual.get(user_id(name), 0) * factor * weight, -3) or 5000 for weight in weights]
                    team = [a + b for a, b in zip(team, goals)]
                    self.target(user_id(name), 3, current, kind, months, goals)
                self.target(lib.dept_id('销售部'), 2, current, kind, months, team)

    def target(self, number, level, year, kind, months, goals):
        created = max(self.world.online, at(lib.next_workday(dt.date(year, 1, 3)), '14:10'))
        record = api('luchuan', 'POST', '/crm/performance-config/create', {
            'objectId': number, 'objectType': level, 'year': year, 'bizType': kind,
            **{f'{month}TargetPrice': goal for month, goal in zip(months, goals)}})
        lib.backdate('crm_performance_config', record, created)

    def hardware_orders(self):
        """合同里的硬件，交给进销存发货：[(签约日, 客户, 合同编号, 负责人, 折扣, {产品: 数量})]"""
        codes = {row['id']: row['no'] for row in rows('SELECT id, no FROM crm_contract')}
        found = []
        for c in D.CUSTOMERS:
            for x in c['deals']:
                lines = {D.HARDWARE[code]: count for code, count in self.items(x) if code in D.HARDWARE}
                if lines and 'state' not in x:
                    found.append((self.world.workday(x['day']), c, codes[x['id']], c['owner'], x['off'], lines))
        return sorted(found, key=lambda item: item[0])

    def summary(self):
        counts = rows(' UNION ALL '.join(f"SELECT '{table}' AS t, COUNT(*) AS n FROM {table}" for table in (
            'crm_clue', 'crm_customer', 'crm_contact', 'crm_business', 'crm_contract', 'crm_receivable_plan', 'crm_receivable',
            'crm_follow_up_record')))
        names = ['线索', '客户', '联系人', '商机', '合同', '回款计划', '回款', '跟进']
        return 'CRM：' + '，'.join(f'{name} {row["n"]}' for name, row in zip(names, counts))


# ---------- 进销存 ----------

MAIN, EAST, SOUTH, REPAIR = D.WAREHOUSES  # 主仓、华东、华南、返修
FAST = ('KT20', 'KT50', 'PB21', 'TB10', 'CARD', 'LACE', 'SLEV', 'MNTW', 'PWR1', 'CBL3')  # 中转仓备的货


class Erp:
    """先在内存里逐日推演订货、发货、补货和收付款，再按先后调用接口，所以每一步都有货、有单可依。"""

    # 接口名 → (表, 单号前缀, 业务日期字段, 没有默认值、新建后要补 0 的列)
    DOCS = {
        'purchase-order': ('erp_purchase_order', 'CGDD', 'orderTime', ('in_count', 'return_count')),
        'purchase-in': ('erp_purchase_in', 'CGRK', 'inTime', ('payment_price',)),
        'purchase-return': ('erp_purchase_return', 'CGTH', 'returnTime', ('refund_price',)),
        'sale-order': ('erp_sale_order', 'XSDD', 'orderTime', ('out_count', 'return_count')),
        'sale-out': ('erp_sale_out', 'XSCK', 'outTime', ('receipt_price',)),
        'sale-return': ('erp_sale_return', 'XSTH', 'returnTime', ('refund_price',)),
        'stock-in': ('erp_stock_in', 'QTRK', 'inTime', ()),
        'stock-out': ('erp_stock_out', 'QCKD', 'outTime', ()),
        'stock-move': ('erp_stock_move', 'QCDB', 'moveTime', ()),
        'stock-check': ('erp_stock_check', 'QCPD', 'checkTime', ()),
        'finance-payment': ('erp_finance_payment', 'FKD', 'paymentTime', ()),
        'finance-receipt': ('erp_finance_receipt', 'SKD', 'receiptTime', ()),
    }
    BILLS = {'purchase-in': 11, 'purchase-return': 12, 'sale-out': 21, 'sale-return': 22}  # 收付款明细的业务类型
    RECORDS = {'stock-in': (10,), 'stock-out': (20,), 'stock-move': (30, 32), 'stock-check': (40, 42), 'sale-out': (50,),
               'sale-return': (60,), 'purchase-in': (70,), 'purchase-return': (80,)}  # 库存流水的业务类型

    def __init__(self, world, contracts):
        self.world, self.rng, self.contracts = world, world.rng, contracts
        self.start = world.ago(world.online.date()) - 20  # 上线三周后开始用进销存
        self.date = world.day(self.start)
        self.agenda = collections.defaultdict(list)  # 日期 → [(当天的先后, 动作, 参数)]
        self.docs, self.all = [], []                 # 当天的单据、全部单据
        self.stock = collections.Counter()           # (仓库, 产品) → 数量
        self.coming = collections.Counter()          # 产品 → 已订未到
        self.promised = collections.Counter()        # 产品 → 已接单未发
        self.shipped = []                            # [(日期, 就近的仓库, 产品, 数量)]
        self.repairs = []                            # [(日期, 产品, 数量)]，在返修仓等检测
        self.bills = collections.defaultdict(list)   # 客户或供应商 → 没结清的单据
        self.ids = {}                                # (类别, 名称) → 编号
        self.known = set()                           # 已经建档的客户

    # ---- 基础资料 ----

    def base(self, kind, key, body, moment=None):
        number = self.ids[kind, key] = api('admin', 'POST', f'/erp/{kind}/create', body)
        self.world.mark('erp_' + kind.replace('-', '_'), number, moment or self.world.setting())

    def setup(self):
        world = self.world
        for name in D.UNITS:
            self.base('product-unit', name, {'name': name, 'status': 0})
        for sort, (root, code, groups) in enumerate(D.ERP_CATEGORIES, 1):
            self.base('product-category', root, {'parentId': 0, 'name': root, 'code': code, 'sort': sort, 'status': 0})
            for index, (name, code) in enumerate(groups, 1):
                self.base('product-category', name, {
                    'parentId': self.ids['product-category', root], 'name': name, 'code': code, 'sort': index, 'status': 0})
        for code in D.ERP_PRODUCTS:
            self.base('product', code, self.product(code, 0))
        for sort, (name, (address, keeper, rent, haul, about)) in enumerate(D.WAREHOUSES.items(), 1):
            self.base('warehouse', name, {'name': name, 'address': address, 'principal': keeper, 'warehousePrice': rent,
                                          'truckagePrice': haul, 'remark': about, 'sort': sort, 'status': 0})
        for sort, (name, number, about) in enumerate(D.ACCOUNTS, 1):
            self.base('account', name, {'name': name, 'no': number, 'remark': about, 'sort': sort, 'status': 0})
        for sort, short in enumerate(D.SUPPLIERS, 1):
            self.base('supplier', short, self.supplier(short, sort, 0))
        self.dealers = []
        for name, contact, about in D.DEALERS:
            dealer = {'name': name, 'code': None, 'owner': 'luchuan', 'area': 0, 'level': 2, 'about': about, 'since': 9999,
                      'people': [{'name': contact, 'phone': world.phone(2700)}]}
            self.dealers.append(dealer)
        # 开始用进销存之前就签约的客户一次建好，之后的在第一次下单时建
        self.buyers = [c for c in D.CUSTOMERS if any('state' not in x for x in c['deals'])]
        for c in self.buyers:
            c['since'] = max(x['day'] for x in c['deals'] if 'state' not in x)
        for c in self.dealers + self.buyers:
            if c['since'] >= self.start:
                self.known.add(c['name'])
                self.do_customer(world.setting(), c)

    def product(self, code, status):
        name, category, unit, spec, buy, sale, least, weight, _, _, _ = D.ERP_PRODUCTS[code]
        return {'name': name, 'barCode': f'20000000{list(D.ERP_PRODUCTS).index(code) + 1:05d}', 'status': status, 'standard': spec,
                'categoryId': self.ids['product-category', category], 'unitId': self.ids['product-unit', unit], 'weight': weight,
                'purchasePrice': buy, 'salePrice': sale, 'minPrice': least, 'expiryDay': 540 if code == 'RBBN' else None,
                'remark': '停产，库存清完为止' if code == 'KT10' else None}

    def supplier(self, short, sort, status):
        name, contact, about = D.SUPPLIERS[short]
        return {'name': name, 'contact': contact, 'mobile': f'1990000{2600 + sort}', 'telephone': f'000-0000{2600 + sort}',
                'email': f'supplier{sort:02d}@example.com', 'remark': about, 'status': status, 'sort': sort,
                'taxNo': f'91000000000000{sort:04d}', 'taxPercent': 13, 'bankName': '示例银行',
                'bankAccount': f'0000 0000 0000 {2600 + sort}', 'bankAddress': '示例银行' + name[:2] + '分行'}

    def do_customer(self, moment, c):
        """进销存里的客户档案，名称和联系人与 CRM 一致。"""
        sort, person = len([key for key in self.ids if key[0] == 'customer']) + 1, c['people'][0]
        self.base('customer', c['name'], {
            'name': c['name'], 'contact': person['name'], 'mobile': person['phone'], 'telephone': f'000-0000{2800 + sort}',
            'email': f'{c["code"] or "dealer%02d" % sort}@example.com', 'remark': c['about'], 'status': 0, 'sort': sort,
            'taxNo': f'92000000000000{sort:04d}', 'taxPercent': 13, 'bankName': '示例银行',
            'bankAccount': f'0000 0000 0000 {2800 + sort}', 'bankAddress': None}, moment)

    # ---- 逐日推演 ----

    def plan(self):
        self.schedule()
        now, today = self.world.now, self.world.today
        # 待审核的单据放在最近一个工作日
        ready = lib.is_workday(today) and now.hour >= 14
        last = today if ready else lib.next_workday(today, -1)
        for ago in range(self.start, -1, -1):
            self.date = self.world.day(ago)
            for _, action, args in sorted(self.agenda.pop(self.date, []), key=lambda item: item[0]):
                action(*args)
            if lib.is_workday(self.date):
                self.reorder()
            if self.date == last:
                self.waiting()
            self.spread()

    def on(self, date, order, action, *args):
        """排到某一天；order 是当天的先后，先入库、后出库。"""
        check(date > self.date or not self.all, f'只能往后排：{date}')
        self.agenda[date].append((order, action, args))

    def soon(self, low, high):
        return lib.next_workday(self.date, self.rng.randint(low, high))

    def doc(self, kind, by, lines, note, **more):
        """记下一张单据。lines: [{code, count, price, ...}]；草稿（draft）不影响库存。"""
        doc = {'kind': kind, 'by': by, 'lines': lines, 'note': note, 'date': self.date, 'share': 0, **more}
        self.docs.append(doc)
        self.all.append(doc)
        return doc

    def note(self, kind):
        return self.rng.choice(D.NOTES[kind] + [None])

    def spread(self):
        """给当天的单据排时间，从 9 点多到傍晚，避开午休；今天的不晚于现在。"""
        now, opens, count = self.world.now, at(self.date, '09:10'), len(self.docs) + 1
        if self.date < self.world.today or now >= at(self.date, '17:40'):
            step = dt.timedelta(minutes=410 / count)  # 9:10 到 12:00，13:40 到 17:40
            times = [opens + step * index for index in range(1, count)]
            times = [moment + dt.timedelta(minutes=100) if moment >= at(self.date, '12:00') else moment for moment in times]
        else:
            if now < opens + dt.timedelta(minutes=30):
                opens = at(self.date, '00:00') + (now - at(self.date, '00:00')) / 2
            step = (now - opens) / count
            times = [opens + step * index for index in range(1, count)]
        for doc, moment in zip(self.docs, times):
            moment = moment.replace(microsecond=0)
            doc['done'] = (moment + min(step / 2, dt.timedelta(minutes=12))).replace(microsecond=0)
            if doc['kind'] == 'customer':
                self.world.book(moment, self.do_customer, doc['partner'])
            else:
                self.world.book(moment, self.do_doc, doc)
        self.docs = []

    def schedule(self):
        """提前知道的事：期初库存、合同里的硬件、每月的零散订单，还有每月固定要做的调拨、盘点和付款。"""
        rng, world = self.rng, self.world
        for group in (('KT20', 'KT10', 'KT50', 'VT08', 'TB10'), ('PB21', 'PB32', 'CP30', 'SW08'), ('CARD', 'LACE', 'SLEV', 'RBBN', 'RD02'),
                      ('MNTW', 'MNTF', 'PWR1', 'CBL3')):
            self.agenda[self.date].append((0, self.opening, (group,)))
        for signed, c, code, owner, off, lines in self.contracts:
            date = lib.next_workday(signed, rng.randint(1, 3))
            if world.ago(signed) < self.start - 3:
                self.agenda[date].append((6, self.sell, (c, lines, f'合同 {code} 的硬件，价格含税', off, 0)))
        months = self.start // 30
        for month in range(months):
            grown = month / (months - 1)
            for _ in range(round(2.6 + 6.4 * grown + rng.random())):
                date = world.workday(30 * (months - month) - rng.randint(1, 29))
                self.agenda[max(date, lib.next_workday(self.date, 2))].append((6, self.small_order, (grown,)))
        for ago, dealer, count in D.CLEARANCE:
            self.agenda[world.workday(ago)].append((6, self.sell, (self.dealers[dealer], {'KT10': count}, '停产机型清库存', 10, 13)))
        first = self.date.replace(day=1)
        while first <= world.today:
            following = (first + dt.timedelta(days=32)).replace(day=1)
            days = [first + dt.timedelta(days=i) for i in range((following - first).days)]
            days = [date for date in days if lib.is_workday(date) and date > lib.next_workday(self.date, 5)]
            if len(days) > 10:
                for index, order, action, args in (  # (当月第几个工作日, 当天的先后, 动作, 参数)
                        (1, 7, self.reorder, (None,)), (3, 3, self.move, (EAST,)), (5, 3, self.move, (SOUTH,)), (8, 3, self.inspect, ()),
                        (rng.randint(2, 8), 4, self.take, ()), (rng.randint(9, len(days) - 3), 4, self.take, ()),
                        (rng.randint(4, len(days) - 2), 1, self.extra, ()),
                        (rng.randint(3, 9), 2, self.take_back, ()), (rng.randint(4, 10), 2, self.send_back, ()),
                        (len(days) - 3, 2, self.take_back if (world.today - first).days < 130 else self.send_back, ()),
                        (-1, 9, self.count, (len(self.agenda),))):
                    self.agenda[days[index]].append((order, action, args))
                for supplier in D.SUPPLIERS:
                    self.agenda[next(date for date in days if date.day >= 10)].append((8, self.pay, (supplier,)))
            first = following
        # 保证昨天和今天都有出入库，周末也算值班发货
        base = lib.next_workday(world.day(1), -4)
        for ago, supplier, codes, goods in ((1, '衡卡', {'CARD': 40, 'LACE': 30}, {'CARD': 6, 'LACE': 4}),
                                            (0, '启霖', {'KT20': 20}, {'KT20': 5, 'CARD': 2})):
            self.agenda[base].append((7, self.buy, (supplier, codes, world.day(ago))))
            self.agenda[lib.next_workday(base)].append((6, self.small_order, (1, goods, world.day(ago))))

    def near(self, partner):
        """发货仓库的先后：先看就近的中转仓，再看主仓。"""
        area = str(partner['area'])
        if area[:2] in ('31', '32', '33'):
            return EAST, MAIN, SOUTH
        return (SOUTH, MAIN, EAST) if area[:2] == '44' else (MAIN, EAST, SOUTH)

    def total(self, code):
        return sum(self.stock[house, code] for house in (MAIN, EAST, SOUTH))

    # ---- 销售 ----

    def small_order(self, grown, goods=None, ship=None):
        """零散订单：从已经签约的客户和代理里挑一家，客户级别越高越常下单。"""
        rng, ago = self.rng, self.world.ago(self.date)
        ready = [c for c in self.buyers if c['since'] > ago + 5]
        partner = rng.choices(ready + self.dealers, [4 - c['level'] for c in ready] + [6] * len(self.dealers))[0]
        title, basket = D.BASKETS[rng.randrange(len(D.BASKETS))]
        if goods:
            title = '加急补货'
        else:
            goods = {code: max(1, round(rng.randint(low, high) * (0.7 + 0.6 * grown))) for code, low, high in basket}
        self.sell(partner, goods, title, rng.choice([0, 0, 0, 2, 3, 5]), 13, ship)

    def sell(self, partner, goods, note, off, tax, ship=None, draft=False, hold=False):
        if partner['name'] not in self.known:
            self.known.add(partner['name'])
            self.doc('customer', 'admin', [], None, partner=partner)
        order = self.doc('sale-order', partner['owner'], [
            {'code': code, 'count': count, 'price': D.ERP_PRODUCTS[code][5], 'tax': tax, 'sent': 0} for code, count in goods.items()],
            note, partner=partner, off=off, draft=draft)
        if draft:
            return order
        for line in order['lines']:
            self.promised[line['code']] += line['count']
        if not hold:
            first = 0.6 if sum(goods.values()) > 12 and self.rng.random() < 0.15 else 1  # 数量大的偶尔分两批发
            self.on(ship or self.soon(1, 4), 5, self.ship, order, first)
        return order

    def ship(self, order, share):
        """就近配货，货不齐就等下一个工作日；share 小于 1 时先发一部分。"""
        lines, taken = [], collections.Counter()
        for item in order['lines']:
            left = item['count'] - item['sent']
            left = min(left, max(1, int(item['count'] * share)))
            houses = self.near(order['partner'])  # 先找一个仓库全部配齐，都不够再拆开
            for house in sorted(houses, key=lambda name: self.stock[name, item['code']] - taken[name, item['code']] < left):
                count = min(left, self.stock[house, item['code']] - taken[house, item['code']])
                if count > 0:
                    lines.append({**item, 'count': count, 'house': house, 'item': item})
                    taken[house, item['code']] += count
                    left -= count
            if left:
                self.on(self.soon(1, 1), 5, self.ship, order, share)
                return
        out = self.doc('sale-out', 'zhaoheng', lines, self.note('sale-out'), partner=order['partner'], order=order, off=order['off'])
        for line in lines:
            self.stock[line['house'], line['code']] -= line['count']
            self.promised[line['code']] -= line['count']
            line['item']['sent'] += line['count']
            self.shipped.append((self.date, self.near(order['partner'])[0], line['code'], line['count']))
        if any(item['sent'] < item['count'] for item in order['lines']):
            self.on(self.soon(3, 6), 5, self.ship, order, 1)
        self.bills[order['partner']['name']].append(out)
        self.on(self.soon(5, 18), 8, self.receive, order['partner'])

    def recent(self, kind, usable):
        """最近三周审核过、还没退过货的一张单据。"""
        since = self.date - dt.timedelta(days=21)
        found = [doc for doc in self.all if doc['kind'] == kind and since <= doc['date'] < self.date and not doc.get('draft')
                 and not doc.get('back') and any(usable(D.ERP_PRODUCTS[line['code']]) for line in doc['lines'])]
        return self.rng.choice(found) if found else None

    def take_back(self, draft=False):
        """客户退回一两台设备，先放返修仓。"""
        out = self.recent('sale-out', lambda product: product[5] > 1000)
        if not out:
            return
        out['back'] = True
        line = self.rng.choice([line for line in out['lines'] if D.ERP_PRODUCTS[line['code']][5] > 1000])
        count = min(line['count'], self.rng.randint(1, 2))
        back = self.doc('sale-return', 'zhaoheng', [{**line, 'count': count, 'house': REPAIR}],
                        D.WAITING['sale-return'] if draft else self.rng.choice(D.SALE_RETURN), partner=out['partner'], order=out['order'],
                        off=out['off'], draft=draft)
        if not draft:
            self.stock[REPAIR, line['code']] += count
            self.repairs.append((self.date, line['code'], count))
            self.bills[out['partner']['name']].append(back)
            self.on(self.soon(4, 9), 8, self.receive, out['partner'])

    def receive(self, partner):
        """收款：这位客户没结清的出库单和退货单放进一张收款单，偶尔只付一半。"""
        bills = [doc for doc in self.bills[partner['name']] if doc['share'] < 1
                 and (doc['kind'] == 'sale-out' or (self.date - doc['date']).days > 7)]
        lines = []
        for doc in bills:
            half = self.half(doc)
            lines.append({'bill': doc, 'all': not half})
            doc['share'] = 0.5 if half else 1
        if not lines:
            return
        refund = all(line['bill']['kind'] == 'sale-return' for line in lines)
        small = partner in self.dealers or refund
        self.doc('finance-receipt', 'yaolan', lines, '退货退款，已和客户确认' if refund else self.note('finance-receipt'), partner=partner,
                 account=D.ACCOUNTS[2 if small else 0][0])
        if any(doc['share'] < 1 for doc in bills):
            self.on(self.soon(12, 20), 8, self.receive, partner)

    def half(self, bill):
        """偶尔先付一半；最近几周多一些，列表里才看得到部分付款的单据。"""
        if bill['kind'].endswith('return') or bill['share']:
            return False
        return self.rng.random() < (0.4 if self.world.ago(self.date) < 24 else 0.1)

    # ---- 采购 ----

    def used(self, code, days=30, house=None):
        """最近一段时间发出的数量。"""
        since = self.date - dt.timedelta(days=days)
        return sum(count for date, near, item, count in self.shipped if item == code and date >= since and house in (None, near))

    def reorder(self, level=0.8):
        """补货：按供应商合并下单，补到一倍半安全库存加一个半月用量。

        平时只补可用数量低于安全库存 level 倍的；每月初 level 为空，全部补齐，采购额才会跟着销售走。
        """
        wanted = collections.defaultdict(dict)
        for code, (_, _, _, _, _, _, _, _, supplier, safety, lot) in D.ERP_PRODUCTS.items():
            ready = self.total(code) + self.coming[code] - self.promised[code]
            if safety and (level is None or ready < safety * level + self.used(code) // 3):
                need = safety * 3 // 2 + self.used(code, 45) - ready
                if need > 0:
                    wanted[supplier][code] = -(-need // lot) * lot  # 按整箱向上取整
        for supplier, goods in wanted.items():
            if supplier == '汇澄' and self.world.ago(self.date) > self.start - 110:
                supplier = '固岭'  # 早先的支架供应商，后来因为质量问题换掉
            self.buy(supplier, goods)

    def buy(self, supplier, goods, arrive=None, draft=False):
        order = self.doc('purchase-order', 'zhaoheng', [
            {'code': code, 'count': count, 'price': D.ERP_PRODUCTS[code][4], 'tax': 13, 'got': 0} for code, count in goods.items()],
            D.WAITING['purchase-order'] if draft else self.note('purchase-order'),
            partner=supplier, off=self.rng.choice([0, 0, 0, 1, 2]), draft=draft)
        if not draft:
            for code, count in goods.items():
                self.coming[code] += count
            order['arrive'] = arrive or self.soon(5, 9)
            self.on(order['arrive'], 1, self.deliver, order, 0.6 if not arrive and self.rng.random() < 0.15 else 1)
        return order

    def deliver(self, order, share, draft=False):
        """到货入主仓，偶尔分两批到。"""
        if order.get('held') and not draft:
            return
        lines = []
        for item in order['lines']:
            count = min(item['count'] - item['got'], max(1, int(item['count'] * share)))
            if count:
                lines.append({**item, 'count': count, 'house': MAIN, 'item': item})
        done = self.doc('purchase-in', 'zhaoheng', lines, D.WAITING['purchase-in'] if draft else self.note('purchase-in'),
                        partner=order['partner'], order=order, off=order['off'],
                        other=self.rng.choice([0, 0, 0, 60, 120, 180]), draft=draft)
        if draft:
            return
        for line in lines:
            line['item']['got'] += line['count']
            self.stock[MAIN, line['code']] += line['count']
            self.coming[line['code']] -= line['count']
        if any(item['got'] < item['count'] for item in order['lines']):
            self.on(self.soon(3, 5), 1, self.deliver, order, 1)
        self.bills[order['partner']].append(done)
        if order['partner'] == '固岭':
            self.on(self.soon(1, 4), 2, self.send_back, done)

    def send_back(self, done=None, draft=False):
        """抽检不合格的退回供应商：贵的退一两件，便宜的退一小批。"""
        done = done or self.recent('purchase-in', lambda product: product[4] > 20)
        if not done or done.get('back'):  # 一张入库单只退一次
            return
        done['back'] = True
        line = self.rng.choice(done['lines'])
        cheap = D.ERP_PRODUCTS[line['code']][4] < 200
        count = min(line['count'], self.rng.randint(4, 12) if cheap else self.rng.randint(1, 3), self.stock[MAIN, line['code']])
        if count <= 0:
            return
        note = D.WAITING['purchase-return'] if draft else '尺寸和图纸不符，整批退回' if done['partner'] == '固岭' else self.rng.choice(D.PURCHASE_RETURN)
        back = self.doc('purchase-return', 'zhaoheng', [{**line, 'count': count, 'house': MAIN}], note, partner=done['partner'],
                        order=done['order'], off=done['off'], draft=draft)
        if not draft:
            self.stock[MAIN, line['code']] -= count
            self.bills[done['partner']].append(back)

    def pay(self, supplier):
        """每月十号前后付上个月的货款，退货从里面扣；偶尔有一张先付一半。"""
        first = self.date.replace(day=1)
        bills = [doc for doc in self.bills[supplier] if doc['share'] < 1 and doc['date'] < first]
        lines = []
        for doc in bills:
            half = self.half(doc)
            lines.append({'bill': doc, 'all': not half})
            doc['share'] = 0.5 if half else 1
        if lines:
            self.doc('finance-payment', 'yaolan', lines, self.note('finance-payment'), partner=supplier, account=D.ACCOUNTS[1][0])

    # ---- 库存 ----

    def goods(self, text):
        for part in text.split():
            code, _, count = part.partition('*')
            yield code, int(count or 1)

    def line(self, code, count, house, **more):
        return {'code': code, 'count': count, 'price': D.ERP_PRODUCTS[code][4], 'house': house, **more}

    def opening(self, codes):
        """期初库存：安全库存的一倍半左右；停产的指纹机全部是存货。"""
        lines = [self.line(code, 58 if code == 'KT10' else round(D.ERP_PRODUCTS[code][9] * self.rng.uniform(1.4, 1.8)), MAIN)
                 for code in codes]
        self.doc('stock-in', 'admin', lines, '期初库存，按盘点表录入')
        for line in lines:
            self.stock[MAIN, line['code']] += line['count']

    def take(self):
        """其他出库：借样机、安装领用、自用、报废；需要归还的过些天再入库。"""
        reason, goods, back, returns = self.rng.choice(D.OTHER_OUT)
        lines = [self.line(code, count, MAIN) for code, count in self.goods(goods) if self.stock[MAIN, code] >= count + 2]
        if not lines:
            return
        partner = self.rng.choice([c for c in self.buyers if c['name'] in self.known]) if '客户' in reason else None
        self.doc('stock-out', 'zhaoheng', lines, reason, partner=partner)
        for line in lines:
            self.stock[MAIN, line['code']] -= line['count']
        gone = {line['code'] for line in lines}
        returns = [(code, count) for code, count in self.goods(returns) if code in gone]
        if returns:
            self.on(self.soon(5, 11), 1, self.put, returns, back, None)

    def extra(self):
        """其他入库：赠送、补发、补录，隔月一次。"""
        if self.date.month % 2:
            reason, goods, supplier = self.rng.choice(D.OTHER_IN)
            self.put(self.goods(goods), reason, supplier)

    def put(self, goods, reason, supplier):
        lines = [self.line(code, count, MAIN) for code, count in goods]
        self.doc('stock-in', 'zhaoheng', lines, reason, partner=supplier or None)
        for line in lines:
            self.stock[MAIN, line['code']] += line['count']

    def move(self, house):
        """每月给中转仓补货，补到最近一个多月的用量。"""
        lines = []
        for code in FAST:
            need = max(round(self.used(code, 40, house) * 1.2), D.ERP_PRODUCTS[code][9] // 6) - self.stock[house, code]
            count = min(need, self.stock[MAIN, code] - D.ERP_PRODUCTS[code][9] // 2)
            if count > 0:
                lines.append(self.line(code, count, MAIN, to=house))
        if lines:
            self.doc('stock-move', 'zhaoheng', lines, f'{house}月度补货')
            self.transfer(lines)

    def transfer(self, lines):
        for line in lines:
            self.stock[line['house'], line['code']] -= line['count']
            self.stock[line['to'], line['code']] += line['count']

    def inspect(self):
        """返修仓检测：修好的调回主仓，修不好的报废。"""
        due = [item for item in self.repairs if (self.date - item[0]).days >= 5]
        self.repairs = [item for item in self.repairs if item not in due]
        good, bad = collections.Counter(), collections.Counter()
        for _, code, count in due:
            (bad if self.rng.random() < 0.25 else good)[code] += count
        if good:
            lines = [self.line(code, count, REPAIR, to=MAIN) for code, count in good.items()]
            self.doc('stock-move', 'zhaoheng', lines, '检测合格，调回主仓')
            self.transfer(lines)
        if bad:
            lines = [self.line(code, count, REPAIR) for code, count in bad.items()]
            self.doc('stock-out', 'zhaoheng', lines, '检测后无法修复，报废')
            for line in lines:
                self.stock[REPAIR, line['code']] -= line['count']

    def count(self, turn, draft=False):
        """月末盘点：每次盘一个仓库的几种货，多数账实相符。"""
        house = (MAIN, MAIN, EAST, MAIN, SOUTH)[turn % 5]
        codes = [code for code in D.ERP_PRODUCTS if self.stock[house, code] > 0]
        codes = sorted(self.rng.sample(codes, min(len(codes), self.rng.randint(5, 8))), key=list(D.ERP_PRODUCTS).index)
        lines = [self.line(code, 0, house, book=self.stock[house, code]) for code in codes]
        for line in self.rng.sample(lines, min(len(lines), self.rng.randint(1, 2))):
            cheap = D.ERP_PRODUCTS[line['code']][4] < 200
            line['count'] = self.rng.choice([-2, -1, 1, 3] if cheap else [-1, 1])
            line['count'] = max(line['count'], -line['book'])
        self.doc('stock-check', 'zhaoheng', lines, D.WAITING['stock-check'] if draft else f'{self.date.month} 月盘点，{house}抽盘', draft=draft)
        if not draft:
            for line in lines:
                self.stock[house, line['code']] += line['count']

    def waiting(self):
        """最近还没审核的单据，每种都有。"""
        rng, notes = self.rng, D.WAITING
        ready = [c for c in self.buyers if c['name'] in self.known]
        for note, goods in zip(notes['sale-order'], ({'KT20': 6, 'MNTW': 6, 'PWR1': 6}, {'PB21': 2, 'MNTF': 2})):
            self.sell(rng.choice(ready), goods, note, 0, 13, draft=True)
        order = self.sell(self.dealers[0], {'CARD': 5, 'RD02': 2}, '工牌耗材补货', 0, 13, hold=True)
        self.doc('sale-out', 'zhaoheng', [{**line, 'house': MAIN} for line in order['lines']], notes['sale-out'],
                 partner=order['partner'], order=order, off=0, draft=True)
        self.buy('蜀屏', {'PB32': 2}, draft=True)
        # 本来今天之后到的一张采购单，提前到了，正在清点
        coming = [doc for doc in self.all if doc['kind'] == 'purchase-order' and doc.get('arrive', self.date) > self.world.today
                  and not any(line['got'] for line in doc['lines'])]
        order = coming[0] if coming else self.buy('联屿', {'PWR1': 100})
        order['held'] = True
        self.deliver(order, 1, draft=True)
        self.send_back(draft=True)
        self.take_back(draft=True)
        self.doc('stock-in', 'zhaoheng', [self.line('LACE', 3, MAIN)], notes['stock-in'], draft=True)
        self.doc('stock-out', 'zhaoheng', [self.line('CARD', 1, MAIN), self.line('LACE', 1, MAIN)], notes['stock-out'], draft=True)
        self.doc('stock-move', 'zhaoheng', [self.line('KT20', 4, MAIN, to=EAST), self.line('CBL3', 10, MAIN, to=EAST)],
                 notes['stock-move'], draft=True)
        self.count(0, draft=True)
        for kind, names, account in (('finance-payment', D.SUPPLIERS, 1), ('finance-receipt', [c['name'] for c in ready], 0)):
            owing = {name: [doc for doc in self.bills[name]
                            if not doc['share'] and doc['date'] < self.date and not doc['kind'].endswith('return')] for name in names}
            owing = {name: bills for name, bills in owing.items() if bills}
            for name in rng.sample(list(owing), min(2, len(owing))):
                lines = [{'bill': doc, 'all': True} for doc in owing[name]]
                for line in lines:
                    line['bill']['share'] = 1
                partner = name if kind == 'finance-payment' else next(c for c in ready if c['name'] == name)
                self.doc(kind, 'yaolan', lines, notes[kind], partner=partner, account=D.ACCOUNTS[account][0], draft=True)

    # ---- 调用接口 ----

    def do_doc(self, moment, doc):
        """建一张单据并审核（草稿不审核）。"""
        kind, order, partner = doc['kind'], doc.get('order'), doc.get('partner')
        table, _, date_field, zeros = self.DOCS[kind]
        body = {date_field: at(doc['date'], '00:00'), 'remark': doc['note'], 'items': [self.item(kind, doc, line) for line in doc['lines']]}
        if isinstance(partner, str):
            body['supplierId'] = self.ids['supplier', partner]
        elif partner:
            body['customerId'] = self.ids['customer', partner['name']]
        if kind.startswith(('sale', 'purchase')):
            body.update(accountId=self.ids['account', D.ACCOUNTS[0 if kind.startswith('sale') else 1][0]], discountPercent=doc['off'])
            if kind.startswith('sale'):
                body['saleUserId'] = user_id(partner['owner'])
            if order:
                body.update(orderId=order['id'], otherPrice=doc.get('other', 0))
            else:
                body['depositPrice'] = self.deposit(doc)
        elif kind.startswith('finance'):
            body.update(financeUserId=user_id('yaolan'), accountId=self.ids['account', doc['account']],
                        discountPrice=self.cents(body['items']))
        number = doc['id'] = api('admin', 'POST', f'/erp/{kind}/create', body)
        if zeros:  # 这些列没有默认值，不补 0 的话，下一步入库、出库、收付款会报错
            values = ', '.join(f'{column} = 0' for column in zeros)
            sql(f'UPDATE {table} SET {values} WHERE id = %s', number)
            if not order:  # 订单的明细也有同样的累计列
                sql(f'UPDATE {table}_items SET {values} WHERE order_id = %s', number)
        if kind in ('sale-order', 'purchase-order'):
            names = {self.ids['product', line['code']]: line['code'] for line in doc['lines']}
            doc['items'] = {names[row['product_id']]: row['id'] for row in rows(
                f'SELECT id, product_id FROM {table}_items WHERE order_id = %s', number)}
        self.world.mark(table, number, moment)
        if not doc.get('draft'):
            api('admin', 'PUT', f'/erp/{kind}/update-status', params={'id': number, 'status': PASSED})
            self.world.mark(table, number, doc['done'])

    def item(self, kind, doc, line):
        if 'bill' in line:
            return self.finance_item(kind, line)
        code = line['code']
        item = {'productId': self.ids['product', code], 'productPrice': line['price'], 'count': line['count']}
        if kind.startswith(('sale', 'purchase')):
            item.update(productUnitId=self.ids['product-unit', D.ERP_PRODUCTS[code][2]], taxPercent=line['tax'])
            if 'order' in doc:
                item.update(orderItemId=doc['order']['items'][code], warehouseId=self.ids['warehouse', line['house']])
        elif kind == 'stock-move':
            item.update(fromWarehouseId=self.ids['warehouse', line['house']], toWarehouseId=self.ids['warehouse', line['to']])
        else:
            item['warehouseId'] = self.ids['warehouse', line['house']]
            if kind == 'stock-check':
                item.update(stockCount=line['book'], actualCount=line['book'] + line['count'])
        return item

    def finance_item(self, kind, line):
        """收付款明细：金额以单据的合计为准；退货记负数。"""
        bill, paid_field = line['bill'], 'payment' if kind == 'finance-payment' else 'receipt'
        back = bill['kind'].endswith('return')
        row = lib.one(f'''SELECT total_price AS total, {'refund' if back else paid_field}_price AS paid
                          FROM {self.DOCS[bill['kind']][0]} WHERE id = %s''', bill['id'])
        total, paid = (round(float(row[name]), 2) for name in ('total', 'paid'))
        now, sign = round(total - paid, 2) if line['all'] else round(total / 2, 2), -1 if back else 1
        done_field = 'paid' if paid_field == 'payment' else 'receipted'
        return {'bizType': self.BILLS[bill['kind']], 'bizId': bill['id'], f'{done_field}Price': sign * paid, f'{paid_field}Price': sign * now}

    def cents(self, items):
        """收付款时偶尔抹掉零头。"""
        total = round(sum(item.get('paymentPrice', item.get('receiptPrice')) for item in items), 2)
        return round(total % 1, 2) if total > 0 and self.rng.random() < 0.4 else 0

    def deposit(self, doc):
        """金额大的订单收两成订金。"""
        total = sum(line['price'] * line['count'] for line in doc['lines'])
        return round(total * 0.2, -2) if total > 30000 else 0

    # ---- 收尾 ----

    def finish(self):
        for kind, name in (('account', D.ACCOUNTS[0][0]), ('warehouse', MAIN)):
            api('admin', 'PUT', f'/erp/{kind}/update-default-status', params={'id': self.ids[kind, name], 'defaultStatus': 'true'})
            sql(f'UPDATE erp_{kind} SET default_status = COALESCE(default_status, 0)')
        gone = list(D.SUPPLIERS).index('固岭') + 1
        api('admin', 'PUT', '/erp/product/update', {'id': self.ids['product', 'KT10'], **self.product('KT10', 1)})
        api('admin', 'PUT', '/erp/supplier/update', {'id': self.ids['supplier', '固岭'], **self.supplier('固岭', gone, 1)})
        self.world.mark('erp_product', self.ids['product', 'KT10'], at(self.world.workday(180), '15:10'))
        self.world.mark('erp_supplier', self.ids['supplier', '固岭'], at(self.world.workday(self.start - 112), '16:20'))
        extra = collections.defaultdict(dict)
        for table, prefix, _, _ in self.DOCS.values():
            codes = numbers(prefix, {number: times[0] for number, times in self.world.marks[table].items()})
            extra[table] = {number: {'no': code} for number, code in codes.items()}
        for doc in self.all:
            if doc['kind'] != 'customer':
                author = str(user_id(doc['by']))
                extra[self.DOCS[doc['kind']][0]][doc['id']].update(creator=author, updater=author if doc.get('draft') else '1')
        self.world.write_times(extra)
        self.copy_numbers()
        self.compare()

    def copy_numbers(self):
        """明细、库存流水和收付款里抄下来的单号、时间、创建人，跟着单据一起改。

        update_time 会在更新时自动变成现在，所以只改单号的语句要把它原样写回去。
        """
        same = 'i.create_time = d.create_time, i.update_time = d.create_time, i.creator = d.creator, i.updater = d.creator'
        for kind, (table, _, _, _) in self.DOCS.items():
            group, name = kind.split('-')
            detail = f'{table}_item' + ('s' if group in ('sale', 'purchase') else '')
            sql(f'UPDATE {detail} i JOIN {table} d ON d.id = i.{name}_id SET {same}')
            if kind in ('sale-out', 'sale-return', 'purchase-in', 'purchase-return'):
                sql(f'UPDATE {table} d JOIN erp_{group}_order o ON o.id = d.order_id SET d.order_no = o.no, d.update_time = d.update_time')
            if kind in self.BILLS:
                finance = 'payment' if group == 'purchase' else 'receipt'
                sql(f'''UPDATE erp_finance_{finance}_item i JOIN {table} d ON d.id = i.biz_id
                        SET i.biz_no = d.no, i.update_time = i.update_time WHERE i.biz_type = %s''', self.BILLS[kind])
            if kind in self.RECORDS:
                sql(f'''UPDATE erp_stock_record r JOIN {table} d ON d.id = r.biz_id SET r.biz_no = d.no, r.create_time = d.update_time,
                        r.update_time = d.update_time WHERE r.biz_type IN %s''', self.RECORDS[kind])
        sql('''UPDATE erp_stock s JOIN (SELECT product_id, warehouse_id, MIN(create_time) AS c, MAX(create_time) AS u
               FROM erp_stock_record GROUP BY 1, 2) r ON r.product_id = s.product_id AND r.warehouse_id = s.warehouse_id
               SET s.create_time = r.c, s.update_time = r.u''')

    def compare(self):
        """库存应该和推演的一致，而且没有负数。"""
        names = {number: key for (kind, key), number in self.ids.items() if kind == 'product'}
        houses = {number: key for (kind, key), number in self.ids.items() if kind == 'warehouse'}
        found = {(houses[row['warehouse_id']], names[row['product_id']]): float(row['count']) for row in rows(
            'SELECT warehouse_id, product_id, count FROM erp_stock')}
        wrong = [(key, found.get(key, 0), count) for key, count in self.stock.items() if found.get(key, 0) != count or count < 0]
        check(not wrong, f'库存和推演的不一致：{wrong[:5]}')

    def summary(self):
        counts = collections.Counter(doc['kind'] for doc in self.all)
        names = {'purchase-order': '采购订单', 'purchase-in': '采购入库', 'purchase-return': '采购退货', 'sale-order': '销售订单', 'sale-out': '销售出库',
                 'sale-return': '销售退货', 'stock-in': '其他入库', 'stock-out': '其他出库', 'stock-move': '调拨', 'stock-check': '盘点',
                 'finance-payment': '付款', 'finance-receipt': '收款'}
        return '进销存：' + '，'.join(f'{name} {counts[kind]}' for kind, name in names.items())
