"""演示数据脚本的公共工具：接口、数据库、日期、人员、审批。

只用 Python 3.9 标准库和 mysql 命令行。地址和账号都读环境变量，默认值对应本地部署：

    SEED_API        接口地址，默认 http://127.0.0.1:48080/admin-api
    DEMO_PASSWORD   所有演示账号的口令，默认与上游初始口令一致
    MYSQL_HOST / MYSQL_PORT / MYSQL_USERNAME / MYSQL_PASSWORD / MYSQL_DATABASE
    MYSQL_BIN       mysql 命令的位置，默认从 PATH 里找
    SEED_TODAY      把“今天”固定成某一天（YYYY-MM-DD），默认取系统日期

常用写法：

    import lib

    lib.api('fangzhou', 'POST', '/oa/note/create', {'title': '……'})      # 返回 data，code 不为 0 时抛 ApiError
    lib.api('fangzhou', 'GET', '/oa/note/page', {'pageNo': 1})            # GET / DELETE 的第四个参数是查询参数
    lib.rows('SELECT id, name FROM system_dept WHERE parent_id = %s', 100)
    lib.sql('UPDATE oa_note SET create_time = %s WHERE id = %s', lib.at(lib.today(), '09:30'), 1)
    lib.insert('oa_attendance', [{...}, {...}], by='fangzhou')            # 自动补齐 creator、tenant_id 等字段

时间格式：请求体里的 LocalDateTime 传毫秒时间戳 `ms(dt)`；LocalDate 传 'YYYY-MM-DD'；
查询参数里的 LocalDateTime 传 'YYYY-MM-DD HH:MM:SS'。
"""
import datetime as dt
import decimal
import json
import os
import re
import shutil
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import xml.etree.ElementTree as ET

API = os.environ.get('SEED_API', 'http://127.0.0.1:48080/admin-api').rstrip('/')
INITIAL_PASSWORD = 'admin123'  # 上游初始口令，全新安装时 admin 用它登录
PASSWORD = os.environ.get('DEMO_PASSWORD') or INITIAL_PASSWORD
TENANT_ID = 1

DB = {
    'host': os.environ.get('MYSQL_HOST', '127.0.0.1'),
    'port': os.environ.get('MYSQL_PORT', '3306'),
    'user': os.environ.get('MYSQL_USERNAME', 'root'),
    'password': os.environ.get('MYSQL_PASSWORD', '123456'),
    'name': os.environ.get('MYSQL_DATABASE', 'ruoyi-vue-pro'),
}

AGENT = 'seed-script'  # 请求的 User-Agent，用来认出脚本自己留下的登录日志

_started = time.time()
_begin = dt.datetime.now().replace(microsecond=0)
_module = ''
_tokens = {}
_cache = {}


# ========== 输出与断言 ==========

def set_module(name):
    """run.py 调用：之后的日志都带上模块名。"""
    global _module
    _module = name


def log(*parts):
    """打印一行进度：耗时、模块名、内容。"""
    print(f'[{time.time() - _started:6.1f}s] {_module:<8}', *parts, flush=True)


def check(condition, message):
    """条件不成立就停下来，并说明原因。"""
    if not condition:
        raise AssertionError(message)


# ========== 接口 ==========

class ApiError(RuntimeError):
    """接口返回的 code 不为 0。"""

    def __init__(self, user, method, path, code, msg):
        super().__init__(f'{method} {path}（{user}）返回 {code}：{msg}')
        self.code, self.msg = code, msg


def _send(method, path, headers, data=None, timeout=60):
    request = urllib.request.Request(API + path, data=data, method=method, headers={'User-Agent': AGENT, **headers})
    for attempt in range(2):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read() or b'{}')
        except urllib.error.HTTPError as error:
            text = error.read().decode('utf-8', 'replace')
            try:
                return json.loads(text)
            except ValueError:
                return {'code': error.code, 'msg': text[:200] or str(error)}
        except urllib.error.URLError as error:
            # 连接被拒绝时请求没有送达，可以放心重试一次
            if attempt or not isinstance(error.reason, ConnectionRefusedError):
                raise RuntimeError(f'后端连不上：{API}（{error.reason}）') from error
            time.sleep(3)


def _login(user, password):
    return _send('POST', '/system/auth/login', {'Content-Type': 'application/json', 'tenant-id': str(TENANT_ID)},
                 json.dumps({'username': user, 'password': password}).encode())


def token(user, refresh=False):
    """登录并缓存令牌；全新安装时 admin 还是初始口令，会自动改用它登录。"""
    if refresh or user not in _tokens:
        reply = _login(user, PASSWORD)
        if reply.get('code') != 0 and user == 'admin' and PASSWORD != INITIAL_PASSWORD:
            reply = _login(user, INITIAL_PASSWORD)
        if reply.get('code') != 0:
            raise ApiError(user, 'POST', '/system/auth/login', reply.get('code'), reply.get('msg'))
        _tokens[user] = reply['data']['accessToken']
    return _tokens[user]


def api_raw(user, method, path, data=None, params=None):
    """调用接口，原样返回 {code, data, msg}。登录过期会重新登录一次。"""
    method = method.upper()
    if method in ('GET', 'DELETE') and data is not None and params is None:
        data, params = None, data
    if params:
        pairs = [(k, v) for k, v in params.items() if v is not None]
        path += ('&' if '?' in path else '?') + urllib.parse.urlencode(pairs, doseq=True)
    body = None if data is None else json.dumps(data, ensure_ascii=False, default=_json_value).encode()
    for refresh in (False, True):
        headers = {'Content-Type': 'application/json', 'tenant-id': str(TENANT_ID),
                   'Authorization': 'Bearer ' + token(user, refresh)}
        reply = _send(method, path, headers, body)
        if reply.get('code') != 401:
            return reply
    return reply


def api(user, method, path, data=None, params=None):
    """以某个用户的身份调用接口，返回 data。

    POST / PUT 的 data 是 JSON 请求体，GET / DELETE 的 data 是查询参数；两者都要时用 params 传查询参数。
    """
    reply = api_raw(user, method, path, data, params)
    if reply.get('code') != 0:
        raise ApiError(user, method.upper(), path, reply.get('code'), reply.get('msg'))
    return reply.get('data')


def finish():
    """收尾：退出脚本登录过的账号，删掉这些登录留下的日志，以及本次执行期间审批产生的短信日志。

    run.py 结束时会调用；自己单独写脚本用 lib 时，最后也调用一次。
    短信渠道是停用的，这些短信没有发出，内容里还带着上游站点的链接，留着没有用。
    """
    for value in _tokens.values():
        _send('POST', '/system/auth/logout', {'tenant-id': str(TENANT_ID), 'Authorization': 'Bearer ' + value}, b'')
    if _tokens:
        # 退出登录只是把令牌标记为删除，行还在
        mine = tuple(_tokens.values())
        sql('''DELETE r FROM system_oauth2_refresh_token r JOIN system_oauth2_access_token a
               ON a.refresh_token = r.refresh_token WHERE a.access_token IN %s''', mine)
        sql('DELETE FROM system_oauth2_access_token WHERE access_token IN %s', mine)
        _tokens.clear()
    sql('DELETE FROM system_login_log WHERE user_agent = %s', AGENT)
    sql('DELETE FROM system_sms_log WHERE create_time >= %s AND send_time IS NULL', _begin)


def upload(user, name, content, directory=None):
    """上传一个脚本自己生成的小文件，返回文件地址。content 可以是 str 或 bytes。"""
    content = content.encode() if isinstance(content, str) else content
    mark = uuid.uuid4().hex
    parts = [f'--{mark}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\n'
             f'Content-Type: application/octet-stream\r\n\r\n'.encode() + content + b'\r\n']
    if directory:
        parts.append(f'--{mark}\r\nContent-Disposition: form-data; name="directory"\r\n\r\n{directory}\r\n'.encode())
    headers = {'Content-Type': f'multipart/form-data; boundary={mark}', 'tenant-id': str(TENANT_ID),
               'Authorization': 'Bearer ' + token(user)}
    reply = _send('POST', '/infra/file/upload', headers, b''.join(parts) + f'--{mark}--\r\n'.encode())
    if reply.get('code') != 0:
        raise ApiError(user, 'POST', '/infra/file/upload', reply.get('code'), reply.get('msg'))
    return reply['data']


def _json_value(value):
    if isinstance(value, dt.datetime):
        return ms(value)
    if isinstance(value, (dt.date, dt.time)):
        return value.isoformat()
    if isinstance(value, decimal.Decimal):
        return float(value)
    if isinstance(value, (set, frozenset)):
        return sorted(value)
    raise TypeError(f'不能转成 JSON：{value!r}')


# ========== 数据库 ==========

def quote(value):
    """把 Python 值写成 SQL 字面量。

    元组、集合写成 (a, b, c)，用于 IN；列表、字典写成 JSON 文本，用于 JSON 字段。
    """
    if value is None:
        return 'NULL'
    if isinstance(value, bool):
        return '1' if value else '0'
    if isinstance(value, (int, float, decimal.Decimal)):
        return str(value)
    if isinstance(value, dt.datetime):
        return f"'{value:%Y-%m-%d %H:%M:%S}'" if not value.microsecond else f"'{value:%Y-%m-%d %H:%M:%S.%f}'"
    if isinstance(value, (dt.date, dt.time)):
        return f"'{value.isoformat()}'"
    if isinstance(value, (tuple, set, frozenset)):
        return '(' + (', '.join(quote(v) for v in value) or 'NULL') + ')'
    if isinstance(value, (list, dict)):
        value = json.dumps(value, ensure_ascii=False)
    text = str(value).replace('\\', '\\\\').replace("'", "\\'").replace('\n', '\\n').replace('\r', '\\r')
    return "'" + text.replace('\0', '') + "'"


def _mysql(statement):
    client = os.environ.get('MYSQL_BIN') or shutil.which('mysql')
    check(client, '找不到 mysql 命令，请把它加入 PATH，或用 MYSQL_BIN 指定')
    command = [client, '--no-defaults', '-h', DB['host'], '-P', DB['port'], '-u', DB['user'],
               '--default-character-set=utf8mb4', '--xml', '--binary-as-hex', DB['name']]
    done = subprocess.run(command, input=statement.encode(), capture_output=True,
                          env={**os.environ, 'MYSQL_PWD': DB['password']})
    if done.returncode:
        message = done.stderr.decode('utf-8', 'replace').strip()
        raise RuntimeError(f'SQL 执行失败：{message}\n{statement[:500]}')
    return done.stdout.decode('utf-8', 'replace')


def _value(field):
    if field.get('{http://www.w3.org/2001/XMLSchema-instance}nil') == 'true':
        return None
    text = field.text or ''
    if text in ('0x00', '0x01'):  # bit(1)
        return int(text, 16)
    # 十位以内的整数转成 int；手机号、带前导 0 的编码、小数和日期都保持字符串
    return int(text) if re.fullmatch(r'-?[1-9]\d{0,9}|0', text) else text


def rows(statement, *args):
    """执行一条查询，返回 [{列名: 值}]。

    参数用 %s 占位，由 quote() 转义；带参数时，语句里本来的 % 要写成 %%。
    十位以内的整数和 bit 转成 int，NULL 是 None，其余（小数、日期、手机号）是字符串。
    """
    text = _mysql(statement % tuple(map(quote, args)) if args else statement)
    # XML 不允许控制字符，先去掉
    text = re.sub('[\x00-\x08\x0b\x0c\x0e-\x1f]', '', text)
    if not text.strip():
        return []
    return [{f.get('name'): _value(f) for f in row} for row in ET.fromstring(text).iter('row')]


def one(statement, *args):
    """执行一条查询，返回第一行；没有数据时返回 None。"""
    found = rows(statement, *args)
    return found[0] if found else None


def sql(statement, *args):
    """执行一条或多条写语句（同一个会话），返回最后一条影响的行数。"""
    text = (statement % tuple(map(quote, args)) if args else statement).strip().rstrip(';')
    found = _mysql(text + ';\nSELECT ROW_COUNT() AS n;')
    return max(0, int(re.findall(r'<field name="n">(-?\d+)</field>', found)[-1]))


def _columns(table):
    key = ('columns', table)
    if key not in _cache:
        found = rows('SELECT column_name AS name FROM information_schema.columns '
                     'WHERE table_schema = %s AND table_name = %s', DB['name'], table)
        check(found, f'没有这张表：{table}')
        _cache[key] = {row['name'] for row in found}
    return _cache[key]


def insert(table, records, by='admin'):
    """插入一行或多行，返回自增编号列表（或 records 里自带的 id）。

    creator、updater（取 by，用户名或编号）、create_time、update_time、tenant_id、deleted 没给时自动补齐。
    """
    records = [records] if isinstance(records, dict) else list(records)
    if not records:
        return []
    columns = _columns(table)
    user = by if isinstance(by, int) else user_id(by)
    now = dt.datetime.now().replace(microsecond=0)
    full = []
    for record in records:
        created = record.get('create_time') or now
        audit = {'creator': str(user), 'updater': str(user), 'create_time': created,
                 'update_time': record.get('update_time') or created, 'tenant_id': TENANT_ID, 'deleted': 0}
        full.append({**{k: v for k, v in audit.items() if k in columns}, **record})
    names = list(dict.fromkeys(name for record in full for name in record))
    values = ',\n'.join('(' + ', '.join(quote(r.get(n)) for n in names) + ')' for r in full)
    listed = ', '.join(f'`{n}`' for n in names)
    found = _mysql(f'INSERT INTO `{table}` ({listed}) VALUES\n{values};\nSELECT LAST_INSERT_ID() AS n;')
    if 'id' in full[0]:
        return [record['id'] for record in full]
    first = int(re.findall(r'<field name="n">(\d+)</field>', found)[-1])
    return list(range(first, first + len(full)))


def backdate(table, ids, created, updated=None, by=None):
    """把接口刚创建的记录改到过去：创建时间、更新时间，必要时连同创建人。"""
    ids = (ids,) if isinstance(ids, (int, str)) else tuple(ids)
    changes = {'create_time': created, 'update_time': updated or created}
    if by is not None:
        changes['creator'] = changes['updater'] = str(by if isinstance(by, int) else user_id(by))
    text = ', '.join(f'`{k}` = {quote(v)}' for k, v in changes.items())
    return sql(f'UPDATE `{table}` SET {text} WHERE id IN {quote(ids)}')


# ========== 日期 ==========

FIXED_HOLIDAYS = {(1, 1), (5, 1), (10, 1), (10, 2), (10, 3)}  # 只含日期固定的法定节日，农历节日和调休不计


def today():
    """今天。所有演示日期都从它推算。"""
    fixed = os.environ.get('SEED_TODAY')
    return dt.date.fromisoformat(fixed) if fixed else dt.date.today()


def day(offset):
    """今天往后 offset 天，负数是过去。"""
    return today() + dt.timedelta(days=offset)


def is_workday(date):
    """周一到周五，且不是日期固定的法定节日。"""
    return date.weekday() < 5 and (date.month, date.day) not in FIXED_HOLIDAYS


def workdays(count=20, until=None):
    """截止 until（含，默认今天）的最近 count 个工作日，从早到晚。"""
    found, date = [], until or today()
    while len(found) < count:
        if is_workday(date):
            found.append(date)
        date -= dt.timedelta(days=1)
    return found[::-1]


def next_workday(date, step=1):
    """date 之后第 step 个工作日；step 为负数时往前找。"""
    move = dt.timedelta(days=1 if step > 0 else -1)
    for _ in range(abs(step)):
        date += move
        while not is_workday(date):
            date += move
    return date


def week(offset=0):
    """某一周的七天，从周一开始；0 是本周，-1 是上周。"""
    monday = today() - dt.timedelta(days=today().weekday()) + dt.timedelta(weeks=offset)
    return [monday + dt.timedelta(days=i) for i in range(7)]


def at(date, clock):
    """某一天的某个时刻：at(today(), '09:30')。"""
    return dt.datetime.combine(date, dt.time.fromisoformat(clock))


def later(moment, minutes):
    """从 moment 往后推 minutes 个工作分钟（工作日 9:00–18:00），用来给审批、回复安排合理的时间。"""
    left = dt.timedelta(minutes=minutes)
    while True:
        date = moment.date()
        opens, closes = at(date, '09:00'), at(date, '18:00')
        if not is_workday(date) or moment >= closes:
            moment = at(next_workday(date), '09:00')
            continue
        moment = max(moment, opens)
        if moment + left <= closes:
            return moment + left
        left -= closes - moment
        moment = closes


def ms(value):
    """接口使用的毫秒时间戳；传日期时取当天零点。"""
    if not isinstance(value, dt.datetime):
        value = dt.datetime.combine(value, dt.time())
    return int(value.timestamp() * 1000)


# ========== 人员与部门 ==========

def people():
    """全部在职演示用户：id、username、name、sex、mobile、email、dept_id、dept、post、leader_id（所在部门负责人）、joined。"""
    if 'people' not in _cache:
        found = rows('''
            SELECT u.id, u.username, u.nickname AS name, u.sex, u.mobile, u.email, u.dept_id, d.name AS dept,
                   d.leader_user_id AS leader_id, DATE(u.create_time) AS joined,
                   (SELECT p.name FROM system_user_post up JOIN system_post p ON p.id = up.post_id
                    WHERE up.user_id = u.id AND up.deleted = 0 ORDER BY up.id LIMIT 1) AS post
            FROM system_users u LEFT JOIN system_dept d ON d.id = u.dept_id
            WHERE u.tenant_id = %s AND u.deleted = 0 AND u.status = 0 ORDER BY u.id''', TENANT_ID)
        for row in found:
            row['joined'] = dt.date.fromisoformat(row['joined'])
        _cache['people'] = found
    return _cache['people']


def person(username):
    """按用户名取一个人，字段见 people()。"""
    for row in people():
        if row['username'] == username:
            return row
    raise KeyError(f'没有这个用户：{username}')


def user_id(username):
    """用户名对应的编号。"""
    return person(username)['id']


def dept_id(name):
    """部门名对应的编号。"""
    row = one('SELECT id FROM system_dept WHERE tenant_id = %s AND deleted = 0 AND name = %s', TENANT_ID, name)
    if not row:
        raise KeyError(f'没有这个部门：{name}')
    return row['id']


def forget():
    """清掉人员、表结构缓存；改过用户或部门之后调用。"""
    _cache.clear()


# ========== 审批 ==========

def tasks(process_id):
    """流程当前的待办：[{id, name, user_id, username}]，流程结束后为空。"""
    return rows('''
        SELECT t.ID_ AS id, t.NAME_ AS name, u.id AS user_id, u.username
        FROM ACT_RU_TASK t JOIN system_users u ON u.id = t.ASSIGNEE_
        WHERE t.PROC_INST_ID_ = %s ORDER BY t.CREATE_TIME_, t.ID_''', process_id)


def approve(process_id, reason='同意', steps=None):
    """由当前审批人依次通过，直到流程结束；steps 限定只通过几步。返回审批过的用户名。"""
    passed = []
    while steps is None or len(passed) < steps:
        pending = tasks(process_id)
        if not pending:
            break
        task = pending[0]
        api(task['username'], 'PUT', '/bpm/task/approve', {'id': task['id'], 'reason': reason})
        passed.append(task['username'])
        check(len(passed) < 20, f'流程 {process_id} 审批了 20 步还没有结束')
    return passed


def reject(process_id, reason):
    """由当前审批人驳回，返回他的用户名。"""
    task = tasks(process_id)[0]
    api(task['username'], 'PUT', '/bpm/task/reject', {'id': task['id'], 'reason': reason})
    return task['username']


def retime_process(process_id, started, *finished):
    """把一条流程改到过去：started 是提交时间，finished 依次是每个人工步骤（通过、驳回、撤销）的时间。

    “审批人就是发起人”“前面已经审批过”之类自动通过的步骤不用给时间，跟着前一步走。
    只改流程自己的时间和抄送时间；业务单据的 create_time 用 backdate 改。
    """
    tables = {  # 表：（主键，时间字段，耗时字段）
        'ACT_HI_PROCINST': ('ID_', ('START_TIME_', 'END_TIME_'), 'DURATION_'),
        'ACT_HI_ACTINST': ('ID_', ('START_TIME_', 'END_TIME_'), 'DURATION_'),
        'ACT_RU_ACTINST': ('ID_', ('START_TIME_', 'END_TIME_'), 'DURATION_'),
        'ACT_HI_TASKINST': ('ID_', ('START_TIME_', 'CLAIM_TIME_', 'END_TIME_', 'LAST_UPDATED_TIME_'), 'DURATION_'),
        'ACT_HI_VARINST': ('ID_', ('CREATE_TIME_', 'LAST_UPDATED_TIME_'), None),
        'ACT_HI_IDENTITYLINK': ('ID_', ('CREATE_TIME_',), None),
        'ACT_HI_COMMENT': ('ID_', ('TIME_',), None),
        'ACT_RU_EXECUTION': ('ID_', ('START_TIME_',), None),
        'ACT_RU_TASK': ('ID_', ('CREATE_TIME_',), None),
    }

    def stamp(text):
        return dt.datetime.fromisoformat(text) if text else None

    process = one('SELECT START_TIME_ AS t FROM ACT_HI_PROCINST WHERE ID_ = %s', process_id)
    check(process, f'没有这个流程：{process_id}')
    begin = stamp(process['t'])
    ends = [stamp(row['t']) for row in rows('''
        SELECT t.END_TIME_ AS t FROM ACT_HI_TASKINST t
        LEFT JOIN ACT_HI_VARINST v ON v.TASK_ID_ = t.ID_ AND v.NAME_ = 'TASK_REASON'
        WHERE t.PROC_INST_ID_ = %s AND t.END_TIME_ IS NOT NULL
          AND COALESCE(v.TEXT_, '') NOT LIKE '%%自动通过' AND COALESCE(v.TEXT_, '') NOT LIKE '%%自动不通过'
        ORDER BY t.END_TIME_, t.START_TIME_''', process_id)]
    check(len(finished) == len(ends), f'流程 {process_id} 有 {len(ends)} 个人工步骤，给了 {len(finished)} 个时间')
    check(all(a <= b for a, b in zip((started, *finished), finished)), f'流程 {process_id} 的时间先后不对')
    # 提交和每个人工步骤是锚点，其余都是它们前后几十毫秒内自动发生的，跟着最近的锚点平移
    anchors = [(begin, started)] + list(zip(ends, finished))

    def moved(old):
        if old <= begin:  # 流程变量会比流程本身早写入几毫秒
            return started
        near, moment = min(anchors, key=lambda anchor: abs(anchor[0] - old))
        return moment + (old - near)

    changes = []
    for table, (key, fields, duration) in tables.items():
        for row in rows(f'SELECT {key} AS pk, {", ".join(fields)} FROM {table} WHERE PROC_INST_ID_ = %s', process_id):
            times = {f: moved(stamp(row[f])) for f in fields if row[f]}
            if duration and row.get('END_TIME_'):
                times[duration] = int((times['END_TIME_'] - times['START_TIME_']).total_seconds() * 1000)
            if times:
                pairs = ', '.join(f'`{k}` = {quote(v)}' for k, v in times.items())
                changes.append(f'UPDATE {table} SET {pairs} WHERE {key} = {quote(str(row["pk"]))}')
    # 抄送表的时间只精确到秒，没法推算，直接取抄送节点（或审批时顺手抄送的那个节点）完成的时间
    changes.append(f'''UPDATE bpm_process_instance_copy c
        JOIN ACT_HI_ACTINST a ON a.PROC_INST_ID_ = c.process_instance_id AND a.ACT_ID_ = c.activity_id
        SET c.create_time = COALESCE(a.END_TIME_, a.START_TIME_), c.update_time = COALESCE(a.END_TIME_, a.START_TIME_)
        WHERE c.process_instance_id = {quote(process_id)}''')
    sql(';\n'.join(changes))


def drop_process(*process_ids):
    """删除指定的流程实例（运行中的也可以），连同待办、历史、抄送；不触发业务回调。

    重跑脚本时用它清掉自己上次造的单据：先从业务表取出 process_instance_id，再删业务行。
    """
    ids = tuple(str(value) for value in process_ids if value)
    if not ids:
        return 0
    history = ('TASKINST', 'ACTINST', 'VARINST', 'DETAIL', 'COMMENT', 'ATTACHMENT', 'IDENTITYLINK', 'TSK_LOG', 'PROCINST')
    running = ('IDENTITYLINK', 'VARIABLE', 'TASK', 'ACTINST', 'EVENT_SUBSCR', 'EXECUTION')
    jobs = ('JOB', 'TIMER_JOB', 'SUSPENDED_JOB', 'DEADLETTER_JOB', 'EXTERNAL_JOB')
    picked = quote(ids)
    statements = ['SET FOREIGN_KEY_CHECKS = 0'] + [
        f'DELETE b FROM ACT_GE_BYTEARRAY b JOIN {table} v ON v.BYTEARRAY_ID_ = b.ID_ WHERE v.PROC_INST_ID_ IN {picked}'
        for table in ('ACT_RU_VARIABLE', 'ACT_HI_VARINST')]
    statements += [f'DELETE FROM ACT_RU_{name} WHERE PROCESS_INSTANCE_ID_ IN {picked}' for name in jobs]
    statements += [f'DELETE FROM ACT_RU_{name} WHERE PROC_INST_ID_ IN {picked}' for name in running]
    # 任务上的候选人记录只带任务编号
    statements.append(f'DELETE i FROM ACT_HI_IDENTITYLINK i JOIN ACT_HI_TASKINST t ON t.ID_ = i.TASK_ID_ '
                      f'WHERE t.PROC_INST_ID_ IN {picked}')
    statements += [f'DELETE FROM ACT_HI_{name} WHERE PROC_INST_ID_ IN {picked}' for name in history]
    statements.insert(-1, f'DELETE FROM bpm_process_instance_copy WHERE process_instance_id IN {picked}')
    return sql(';\n'.join(statements))


def clean_process(*keys):
    """删除某些流程标识下的全部流程实例、待办和抄送，流程定义保留。

    会连同使用者自己发起的一起删；只想清掉脚本造的，用 drop_process。
    运行中的流程被删除时会回写业务单据的状态，所以要先调用它，再删业务表。
    """
    for key in keys:
        for model in api('admin', 'GET', '/bpm/model/list') or []:
            if model['key'] == key:
                api('admin', 'DELETE', '/bpm/model/clean', {'id': model['id']})
