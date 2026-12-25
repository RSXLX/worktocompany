"""项目管理与知识库：标签、模板、项目、迭代、工作项，以及知识库、文档和每个人的分组、收藏、浏览记录。

内容都写在 data/pms.py，这里只负责按它创建。编号、动态、站内信由真实接口产生，创建完再把时间改到过去，
所以燃尽图、完成趋势、工时表和“最近使用”都有内容。日期全部相对今天推算。

可以重复执行：项目、知识库、模板按“名称 + 创建人”找到上次写的，连同里面后来加的内容一起删掉重建；
标签和个人分组只补缺少的。使用者自己建的项目、知识库、标签不动。
"""
import collections
import datetime as dt
import functools
import html as escape_html
import importlib.util
import io
import json
import math
import pathlib
import re
import struct
import zipfile
import zlib

import lib
from lib import api, at, check, log, one, rows, sql


def _load(name):
    spec = importlib.util.spec_from_file_location('seed_pms_data', pathlib.Path(__file__).parent / name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


DATA = _load('data/pms.py')
TODO, DOING, DONE = DATA.TODO, DATA.DOING, DATA.DONE

PROJECT_TYPES = {'通用': 1, '敏捷': 2}
ITEM_TYPES = {'需求': 2, '任务': 3, '缺陷': 4}
PRIORITIES = {'无': 0, '低': 1, '中': 2, '高': 3}
CAUSES = {'功能问题': 1, '界面优化': 2, '易用性': 3, '安全': 4, '性能': 5, '代码错误': 6}
ADMIN, WRITER, READER = 2, 3, 4  # 项目成员权限；1 是拥有者，由创建项目产生
UPLOADS = 'demo-pms'  # 脚本上传的文件都放在这个目录，重跑时据此删除
LABELS = {}  # 工作项标签：名称 -> 编号，run() 里填
DOC_LABELS = {}  # 文档标签，同上

LIBRARY, FOLDER, DOCUMENT, FILE = 1, 2, 3, 4  # 知识库里的对象类型，文档类型用后两个
LIBRARY_ADMIN, LIBRARY_MEMBER = 2, 3  # 知识库成员级别；1 是创建人
CAN_EDIT, CAN_PREVIEW = 2, 3  # 目录权限；1 是可管理

# 现在。演示数据里不能有晚于它的记录
NOW = min(dt.datetime.now(), at(lib.today(), '23:59')).replace(microsecond=0) - dt.timedelta(minutes=2)


# ==================== 日期与文字 ====================

@functools.lru_cache(maxsize=None)
def wd(n):
    """相对今天的第 n 个工作日；今天休息时，0 是上一个工作日。"""
    base = lib.today() if lib.is_workday(lib.today()) else lib.next_workday(lib.today(), -1)
    return lib.next_workday(base, n) if n else base


def tick(n, clock, seed=0):
    """第 n 个工作日的某个时刻，按 seed 错开几分钟，免得所有记录都落在整点。"""
    return at(wd(n), clock) + dt.timedelta(minutes=seed % 17)


def dates(text):
    """把 {2} 换成“12 月 29 日”，{2!} 换成“12 月 29 日（周二）”。"""
    def written(match):
        date = wd(int(match.group(1)))
        weekday = f'（周{"一二三四五六日"[date.weekday()]}）' if match.group(2) else ''
        return f'{date.month} 月 {date.day} 日{weekday}'
    return re.sub(r'\{([+-]?\d+)(!?)\}', written, text)


def html(text):
    """把简化标记转成富文本。

    支持 ## 和 ### 标题、- 列表、1. 编号、> 引用、| 表格 |（第一行是表头）、``` 代码、**粗体**、`代码`，其余每行一段。
    """
    def inline(line):
        line = escape_html.escape(line, quote=False)
        line = re.sub(r'`([^`]+)`', r'<code>\1</code>', line)
        return re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', line)

    def row(line, tag):
        return '<tr>' + ''.join(f'<{tag}>{inline(cell.strip())}</{tag}>' for cell in line.strip('|').split('|')) + '</tr>'

    parts, lines = [], dates(text.strip()).split('\n')
    while lines:
        line = lines.pop(0).strip()
        if line.startswith('```'):
            code = []
            while not lines[0].strip().startswith('```'):
                code.append(lines.pop(0))
            lines.pop(0)
            parts.append('<pre><code>' + escape_html.escape('\n'.join(code), quote=False) + '</code></pre>')
        elif line.startswith('#'):
            level, title = line.split(' ', 1)
            parts.append(f'<h{len(level)}>{inline(title)}</h{len(level)}>')
        elif line:
            mark = next((m for m in (r'- ', r'\d+\. ', r'> ', r'\|') if re.match(m, line)), None)
            group = [line]
            while mark and lines and re.match(mark, lines[0].strip()):
                group.append(lines.pop(0).strip())
            if mark is None:
                parts.append(f'<p>{inline(line)}</p>')
            elif mark == r'\|':
                parts.append('<table><thead>' + row(group[0], 'th') + '</thead><tbody>'
                             + ''.join(row(item, 'td') for item in group[1:]) + '</tbody></table>')
            else:
                cells = [inline(re.sub('^' + mark, '', item)) for item in group]
                tag = {r'- ': 'ul', r'\d+\. ': 'ol'}.get(mark)
                parts.append(f'<{tag}>' + ''.join(f'<li>{cell}</li>' for cell in cells) + f'</{tag}>' if tag
                             else '<blockquote>' + ''.join(f'<p>{cell}</p>' for cell in cells) + '</blockquote>')
    return ''.join(parts)


Comment = collections.namedtuple('Comment', 'day clock user text reply')


def talk(text):
    """解析评论。每行是“用户名 第几个工作日 时刻 内容”，> 开头表示回复上一条主评论。"""
    found = []
    for line in filter(None, map(str.strip, (text or '').split('\n'))):
        reply = line.startswith('> ')
        user, day, clock, words = line[2 if reply else 0:].split(' ', 3)
        check(found or not reply, f'第一条评论不能是回复：{line}')
        found.append(Comment(int(day), clock, user, dates(words), reply))
    return found


def names(text):
    """空格分隔的用户名或标签。"""
    return (text or '').split()


# ==================== 改时间 ====================

_changes = []


def stamp(table, key, created, updated=None, **fields):
    """记下一条记录的创建、更新时间和其他要改的列，攒到 flush() 一起执行。key 是编号或查询条件。"""
    values = {'create_time': created, 'update_time': updated or created, **fields}
    pairs = ', '.join(f'`{name}` = {lib.quote(value)}' for name, value in values.items())
    _changes.append(f'UPDATE `{table}` SET {pairs} WHERE ' + (f'id = {key}' if isinstance(key, int) else key))


def flush():
    if _changes:
        sql(';\n'.join(_changes))
        _changes.clear()


# ==================== 脚本自己生成的文件 ====================

def xlsx(table):
    """只有一张工作表的 xlsx。"""
    def cell(value, column, line):
        place = f'{chr(65 + column)}{line}'
        if isinstance(value, (int, float)):
            return f'<c r="{place}"><v>{value}</v></c>'
        return f'<c r="{place}" t="inlineStr"><is><t>{escape_html.escape(dates(str(value)))}</t></is></c>'

    main = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    office = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    package = 'http://schemas.openxmlformats.org/package/2006'
    kind = 'application/vnd.openxmlformats-officedocument.spreadsheetml'
    widths = [max(len(str(line[i])) for line in table) * 2 + 4 for i in range(len(table[0]))]
    body = ''.join(f'<row r="{n}">' + ''.join(cell(v, i, n) for i, v in enumerate(line)) + '</row>'
                   for n, line in enumerate(table, 1))
    columns = ''.join(f'<col min="{i}" max="{i}" width="{min(w, 60)}" customWidth="1"/>' for i, w in enumerate(widths, 1))
    files = {
        '[Content_Types].xml': f'<Types xmlns="{package}/content-types">'
                               '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                               '<Default Extension="xml" ContentType="application/xml"/>'
                               f'<Override PartName="/xl/workbook.xml" ContentType="{kind}.sheet.main+xml"/>'
                               f'<Override PartName="/xl/worksheets/sheet1.xml" ContentType="{kind}.worksheet+xml"/></Types>',
        '_rels/.rels': f'<Relationships xmlns="{package}/relationships"><Relationship Id="rId1" '
                       f'Type="{office}/officeDocument" Target="xl/workbook.xml"/></Relationships>',
        'xl/workbook.xml': f'<workbook xmlns="{main}" xmlns:r="{office}"><sheets>'
                           '<sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>',
        'xl/_rels/workbook.xml.rels': f'<Relationships xmlns="{package}/relationships"><Relationship Id="rId1" '
                                      f'Type="{office}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
        'xl/worksheets/sheet1.xml': f'<worksheet xmlns="{main}"><cols>{columns}</cols><sheetData>{body}</sheetData></worksheet>',
    }
    packed = io.BytesIO()
    with zipfile.ZipFile(packed, 'w', zipfile.ZIP_DEFLATED) as archive:
        for name, content in files.items():
            archive.writestr(name, '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n' + content)
    return packed.getvalue()


def png(width, height, background, boxes):
    """由色块组成的图片：boxes 是 (左, 上, 右, 下, 颜色)，后面的盖住前面的。"""
    def rgb(color):
        return bytes.fromhex(color.lstrip('#'))

    canvas = [bytearray(rgb(background) * width) for _ in range(height)]
    for left, top, right, bottom, color in boxes:
        strip = rgb(color) * (right - left)
        for y in range(top, bottom):
            canvas[y][left * 3:right * 3] = strip

    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))

    pixels = zlib.compress(b''.join(b'\0' + bytes(line) for line in canvas), 9)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', pixels) + chunk(b'IEND', b''))


def layout_png():
    """六楼东区的布局示意：靠窗三排工位，中间会议室，右侧培训室。"""
    boxes = [(20, 20, 940, 560, '#F6F4EF'), (20, 270, 940, 300, '#E9E4D8')]
    for row in range(3):
        for column in range(12):
            left, top = 50 + column * 48 + column // 4 * 24, 60 + row * 66
            boxes += [(left, top, left + 40, top + 28, '#8FB3A5'), (left + 12, top + 32, left + 28, top + 44, '#5E7F73')]
    boxes += [(50, 330, 230, 530, '#C9D6E6'), (90, 390, 190, 470, '#7C97B8'),
              (260, 330, 440, 530, '#C9D6E6'), (300, 390, 400, 470, '#7C97B8'),
              (470, 330, 660, 530, '#EDE3CF'), (720, 60, 910, 530, '#E6D3C5')]
    boxes += [(750 + column * 48, 110 + row * 60, 780 + column * 48, 134 + row * 60, '#B98A6A')
              for row in range(6) for column in range(3)]
    return png(960, 580, '#FFFFFF', boxes)


@functools.lru_cache(maxsize=None)
def stored(user, name):
    """上传 DATA.SHEETS 里的表格或布局图，返回 (地址, 字节数)。同名文件一次执行只传一份。"""
    content = layout_png() if name.endswith('.png') else xlsx(DATA.SHEETS[name])
    return lib.upload(user, name, content, UPLOADS), len(content)


# ==================== 清理 ====================

def mine(table, pairs):
    """按“名称 + 创建人”找到上次写的记录编号。"""
    wanted = {(name, str(lib.user_id(user))) for name, user in pairs}
    found = rows(f'SELECT id, name, creator FROM {table} WHERE tenant_id = %s AND name IN %s',
                 lib.TENANT_ID, tuple(name for name, _ in wanted) or ('',))
    return tuple(row['id'] for row in found if (row['name'], str(row['creator'])) in wanted)


def clean():
    """删掉上次写的项目、知识库、模板、文件和它们带出来的站内信。"""
    sql('DELETE FROM pms_project_template WHERE id IN %s',
        mine('pms_project_template', [(template[0], 'admin') for template in DATA.TEMPLATES]))
    projects = mine('pms_project', [(spec['name'], spec['owner']) for spec in DATA.PROJECTS])
    if projects:
        sql('DELETE c FROM pms_work_item_comment c JOIN pms_work_item w ON w.id = c.work_item_id '
            'WHERE w.project_id IN %s', projects)
        for table in ('member', 'user_sort', 'work_log', 'activity', 'board', 'status'):
            sql(f'DELETE FROM pms_work_item_{table} WHERE project_id IN %s', projects)
        for table in ('work_item', 'iteration', 'project_member', 'project_announcement', 'project_favorite',
                      'project_group_relation'):
            sql(f'DELETE FROM pms_{table} WHERE project_id IN %s', projects)
        sql('DELETE FROM pms_project WHERE id IN %s', projects)
        drop_messages('pms_work_item_assigned', r'project/detail/(\d+)', {str(number) for number in projects})

    sql('DELETE FROM pms_knowledge_library_template WHERE id IN %s',
        mine('pms_knowledge_library_template', [(template[0], 'admin') for template in DATA.LIBRARY_TEMPLATES]))
    libraries = mine('pms_knowledge_library', [(spec['name'], spec['owner']) for spec in DATA.LIBRARIES])
    if libraries:
        tokens = rows('SELECT s.token FROM pms_knowledge_document_share s '
                      'JOIN pms_knowledge_document d ON d.id = s.document_id WHERE d.library_id IN %s', libraries)
        drop_messages('pms_knowledge_document_shared', r'share/(\w+)', {row['token'] for row in tokens})
        for table in ('comment', 'like', 'share'):
            sql(f'DELETE x FROM pms_knowledge_document_{table} x JOIN pms_knowledge_document d ON d.id = x.document_id '
                'WHERE d.library_id IN %s', libraries)
        sql('DELETE m FROM pms_knowledge_content_permission_member m '
            'JOIN pms_knowledge_content_permission p ON p.id = m.permission_id WHERE p.library_id IN %s', libraries)
        for table in ('content_permission', 'library_member', 'folder', 'document', 'recycle_record', 'favorite',
                      'view_record', 'group_relation'):
            sql(f'DELETE FROM pms_knowledge_{table} WHERE library_id IN %s', libraries)
        sql('DELETE FROM pms_knowledge_library WHERE id IN %s', libraries)

    for row in rows('SELECT id FROM infra_file WHERE deleted = 0 AND path LIKE %s', UPLOADS + '/%'):
        api('admin', 'DELETE', '/infra/file/delete', {'id': row['id']})
    for table in ('infra_file', 'infra_file_content'):  # 接口只做逻辑删除，不清掉会越积越多
        sql(f'DELETE FROM {table} WHERE deleted = 1 AND path LIKE %s', UPLOADS + '/%')


def drop_messages(template, pattern, gone):
    """删掉指向已删除对象的站内信。pattern 从消息参数里取出对象编号。"""
    found = []
    for row in rows('SELECT id, template_params AS params FROM system_notify_message WHERE template_code = %s', template):
        match = re.search(pattern, row['params'] or '')
        if match and match.group(1) in gone:
            found.append(row['id'])
    if found:
        sql('DELETE FROM system_notify_message WHERE id IN %s', tuple(found))


# ==================== 标签与项目模板 ====================

def ensure_labels(path, table, labels):
    """补齐标签，返回 {名称: 编号}。"""
    have = {label['name']: label['id'] for label in api('admin', 'GET', path + '/list')}
    for n, (name, color) in enumerate(labels):
        if name not in have:
            have[name] = api('admin', 'POST', path + '/create', {'name': name, 'color': color})
            stamp(table, have[name], tick(-115, '10:00', n))
    return have


def columns(flow):
    """把看板列展开成 [(状态, 语义, 所在列)]。"""
    return [(name, column[1], column[0]) for column in flow for name in (column[0], *column[2:])]


def create_templates():
    codes = {'需求': 'requirement', '任务': 'task', '缺陷': 'defect'}
    for name, kind, sort, status, text, flows in DATA.TEMPLATES:
        statuses, boards = [], []
        for item_type, flow in flows.items():
            numbered = {status_name: f'{codes[item_type]}_{n}' for n, (status_name, _, _) in enumerate(columns(flow), 1)}
            for n, column in enumerate(flow, 1):
                board = f'{codes[item_type]}_board_{n}'
                inside = (column[0], *column[2:])
                boards.append({'code': board, 'name': column[0], 'workItemType': ITEM_TYPES[item_type], 'sort': n * 10,
                               'statusCodes': [numbered[status_name] for status_name in inside]})
                statuses += [{'code': numbered[status_name], 'name': status_name, 'workItemType': ITEM_TYPES[item_type],
                              'statusType': column[1], 'defaultStatus': n == 1 and status_name == column[0],
                              'sort': int(numbered[status_name].rsplit('_', 1)[1]) * 10, 'boardCode': board}
                             for status_name in inside]
        number = api('admin', 'POST', '/pms/pm/project-template/create', {
            'name': name, 'description': text, 'projectType': PROJECT_TYPES[kind], 'status': status, 'sort': sort,
            'itemTypes': [ITEM_TYPES[item_type] for item_type in flows], 'statuses': statuses, 'boards': boards})
        stamp('pms_project_template', number, tick(-120, '10:20', sort), tick(-64, '15:10', sort))


# ==================== 项目 ====================

def create_project(spec, order):
    """创建项目、成员、看板、公告、迭代和工作项，返回项目编号。"""
    owner, (created, start, end) = spec['owner'], spec['days']
    begun = tick(created, '10:10', order)
    project = api(owner, 'POST', '/pms/pm/project/create', {
        'name': spec['name'], 'type': PROJECT_TYPES[spec['type']], 'level': spec['level'], 'icon': spec['icon'],
        'description': dates(spec['text']), 'openStatus': spec['open'],
        'startTime': at(wd(start), '09:00'), 'endTime': at(wd(end), '18:00')})
    levels = {user: level for key, level in (('admins', ADMIN), ('writers', WRITER), ('readers', READER))
              for user in names(spec.get(key))}
    api(owner, 'PUT', '/pms/pm/project-member/update-list', {
        'projectId': project, 'members': [{'userId': lib.user_id(user), 'level': level} for user, level in levels.items()]})
    stamp('pms_project_member', f'project_id = {project}', begun)
    for user in levels:  # 项目开始后才入职的，加入项目的时间顺延到入职第三天
        if lib.person(user)['joined'] > begun.date():
            joined = at(lib.next_workday(lib.person(user)['joined'], 2), '11:00')
            stamp('pms_project_member', f'project_id = {project} AND user_id = {lib.user_id(user)}', joined)

    kinds = ['任务'] if spec['type'] == '通用' else list(ITEM_TYPES)
    flows = {kind: spec.get('flows', {}).get(kind, DATA.PLAIN) for kind in kinds}
    statuses = {kind: setup_board(project, owner, kind, flow) for kind, flow in flows.items()}
    for table in ('status', 'board'):
        stamp(f'pms_work_item_{table}', f'project_id = {project}', begun, begun + dt.timedelta(minutes=25))
    for user, day, text in spec['notices']:
        number = api(user, 'POST', '/pms/pm/project-announcement/create', {'projectId': project, 'content': dates(text)})
        stamp('pms_project_announcement', number, tick(day, '10:05', number))

    sprints = {plan['name']: create_sprint(project, spec, plan) for plan in spec.get('sprints', ())}
    create_items(project, spec, flows, statuses, sprints)

    updated, fields = begun, {}
    if 'life' in spec:
        action, day, who = spec['life']
        path, column = {'归档': ('archive', 'archive_time'), '回收': ('recycle', 'recycle_time')}[action]
        api(who, 'PUT', f'/pms/pm/project/{path}', params={'id': project})
        updated = tick(day, '17:20', order)
        fields = {column: updated, 'access_time': updated}
    stamp('pms_project', project, begun, updated, **fields)
    return project


def setup_board(project, owner, kind, flow):
    """把默认的三个状态改成 flow 里的看板列，返回 {状态: 编号}。"""
    scope = {'projectId': project, 'type': ITEM_TYPES[kind]}
    path = '/pms/pm/work-item-status'
    spare = {status['statusType']: status for status in api(owner, 'GET', path + '/list', scope)}
    if flow == DATA.PLAIN:
        return {status['name']: status['id'] for status in spare.values()}
    ids = {}
    for name, meaning, _ in columns(flow):
        old = spare.pop(meaning, None)  # 默认状态每种语义一个，改名后作为这种语义的第一个状态
        if old is None:
            ids[name] = api(owner, 'POST', path + '/create', {
                'projectId': project, 'workItemType': ITEM_TYPES[kind], 'name': name, 'statusType': meaning})
        else:
            ids[name] = old['id']
            if old['name'] != name:
                api(owner, 'PUT', path + '/update', {'id': old['id'], 'name': name, 'statusType': meaning})
    api(owner, 'PUT', path + '/update-sort', {'statusIds': list(ids.values())})
    boards = {number: board['id'] for board in api(owner, 'GET', path + '/get-board-config', scope)['boards']
              for number in board['statusIds']}
    api(owner, 'PUT', path + '/update-board-config', {
        'projectId': project, 'workItemType': ITEM_TYPES[kind],
        'boards': [{'id': boards.get(ids[column[0]]), 'name': column[0],
                    'statusIds': [ids[name] for name in (column[0], *column[2:])]} for column in flow]})
    return ids


def create_sprint(project, spec, plan):
    """创建迭代，并按起止日期开始、完成；返回 (编号, 创建那天)。"""
    owner, (start, end) = plan['owner'], plan['days']
    period = {'startTime': at(wd(start), '09:00'), 'endTime': at(wd(end), '18:00')}
    number = api(spec['by'], 'POST', '/pms/pm/iteration/create', {
        'projectId': project, 'name': plan['name'], 'ownerUserId': lib.user_id(owner), **period,
        'target': dates(plan['target']), 'description': dates(plan['text'])})
    planned = min(start - 3, -1)
    updated, fields = tick(planned, '10:20', number), {}
    if start <= 0:
        api(owner, 'PUT', '/pms/pm/iteration/start', {'id': number, **period})
        updated = tick(start, '09:30', number)
    if end < 0:
        api(owner, 'PUT', '/pms/pm/iteration/complete', params={'id': number})
        updated = tick(end, '18:05', number)
        fields = {'finish_time': updated}
    stamp('pms_iteration', number, tick(planned, '10:20', number), updated, **fields)
    return number, planned


# ==================== 工作项 ====================

def flatten(spec):
    """展开迭代、子工作项和关联事项，按提出时间排序；被引用的排在引用它的前面。"""
    found = []

    def walk(items, sprint, parent=None, source=None):
        for item in items:
            entry = {**item, 'sprint': sprint, 'parent': parent, 'source': source, 'by': item.get('by') or spec['by']}
            check(all(ref is None or ref['days'][0] <= entry['days'][0] for ref in (parent, source)),
                  f'提出时间早于它关联的事项：{entry["title"]}')
            found.append(entry)
            walk(item.get('parts', ()), sprint, parent=entry)
            walk(item.get('related', ()), sprint, source=entry)

    for plan in spec.get('sprints', ()):
        walk(plan['items'], plan['name'])
    walk(spec.get('backlog', ()), None)
    found.sort(key=lambda item: item['days'][0])
    # 同一天提出的，从上午到下午依次错开
    for day, same in ((day, [item for item in found if item['days'][0] == day]) for day in {i['days'][0] for i in found}):
        for order, item in enumerate(same):
            item['at'] = min(at(wd(day), '09:32') + dt.timedelta(minutes=order * min(37, 480 // len(same))), NOW)
    return found


Event = collections.namedtuple('Event', 'at user action value')


def role(item):
    """这条事项属于哪类工作，用来选工时说明：先看标签，再看负责人的岗位。"""
    if item['kind'] != '任务':
        return {'需求': '产品', '缺陷': '缺陷'}[item['kind']]
    tags, post = names(item['tags']), lib.person(item['owner'])['post'] or ''
    known = [name for name in DATA.WORK_NOTES if name in tags] or [name for name in DATA.WORK_NOTES if name in post]
    return known[0] if known else '职能'


def history(item, flow, planned):
    """推算工作项从提出到现在发生过的事，按时间排列。planned 是所属迭代创建的那天。"""
    days, owner, state, seed = item['days'], item['owner'], item['state'], sum(map(ord, item['title']))
    created = days[0]
    meaning = {name: kind for name, kind, _ in columns(flow)}
    main = [column[0] for column in flow]
    path = main[1:main.index(state) + 1] if state in main else [state]
    if role(item) not in ('前端', '后端'):  # 测试、设计、文档类的任务没有联调这一步
        path = [name for name in path if name != '联调中' or name == state]
    ended, started = meaning[state] == DONE, meaning[state] != TODO
    if started:
        check(len(days) > 2 and days[1] <= 0, f'已经开始的事项要写开始和截止时间：{item["title"]}')
        start = max(created, days[1])
        last = days[3] if len(days) > 3 else min(days[2], 0) if ended else max(start, min(days[2], -1))
        check(start <= last <= 0, f'完成时间早于开始时间：{item["title"]}')
    # 待验证、待验收、待发布：负责人做完以后才交给别人，当天下班前处理完
    waits = [name for name in path if meaning[name] == DOING and name.startswith('待')]
    finish = ('15:20', '15:40') if ended and waits else ('17:05', '17:22')
    events = []

    def add(day, clock, user, action, value):
        check(day >= created, f'{item["title"]}：{action} 早于提出时间')
        events.append(Event(tick(day, clock, seed), user, action, value))

    # 迭代是后来才排的：先进待规划，迭代建好那天再放进去
    if planned is not None and created < planned:
        add(planned, '10:30', item['by'], 'plan', None)
    active = [name for name in path if meaning[name] == DOING and name not in waits]
    for name in path:
        if meaning[name] == TODO:
            add(planned if planned and planned > created else min(created + 1, -1 if created < 0 else 0),
                '11:05', item['by'], 'move', name)
        elif name in waits:
            pass  # 放在登记工时和进度之后
        elif meaning[name] == DOING:
            n = active.index(name)
            add(start + round((last - start) * n / len(active)), ('09:40', '11:20', '14:30')[n], owner, 'move', name)
        else:
            closer = item['by'] if item['kind'] == '缺陷' else owner
            add(*item.get('passed', (last, '17:40')), closer, 'move', name)

    # 直接关闭、没有走完流程的事项进度是 0
    progress = 0 if not started or state not in main else 100 if ended else item['progress']
    check(progress is not None, f'进行中的事项要写进度：{item["title"]}')
    if progress:
        day = last
        for n, (day, hours, left, note) in enumerate(work_logs(item, start, last, progress, ended, seed)):
            clock = finish[0] if day == last else ('11:45', '16:10', '17:20')[(seed + n) % 3]
            add(day, clock, owner, 'log', {'actualHours': hours, 'remainingHours': left, 'description': note})
        add(last if ended or waits else day, finish[1], owner, 'edit', {'progress': 0})
    for name in waits:
        add(last, finish[1], owner, 'move', name)
    if 'edit' in item:
        user, day, before = item['edit']
        names_of = {'due': lambda n: ('endTime', at(wd(n), '18:00')), 'level': lambda v: ('priority', PRIORITIES[v])}
        add(day, '15:35', user, 'edit', dict(names_of[key](value) for key, value in before.items()))
    for comment in talk(item.get('say')):
        check(comment.day >= created, f'{item["title"]}：评论早于提出时间')
        events.append(Event(at(wd(comment.day), comment.clock), comment.user, 'say', comment))

    events.sort(key=lambda event: event.at)
    moment = item['at']
    for n, event in enumerate(events):  # 同一天里先后倒了的往后推，不晚于现在
        moment = min(max(event.at, moment + dt.timedelta(minutes=4)), NOW)
        events[n] = event._replace(at=moment)
    return events, progress


_busy = collections.Counter()  # (用户, 第几天) -> 已登记的工时，跨项目累计


def work_logs(item, start, last, progress, ended, seed):
    """把投入的工时分到开始和结束之间的几天里：[(第几天, 小时, 剩余, 说明)]。每人每天不超过 8 小时。"""
    hours, owner = item['hours'] or 0, item['owner']
    total = round(hours * progress / 100)
    if ended and total >= 8 and seed % 3 == 0:
        total -= 1
    free = {day: 8 - _busy[owner, day] for day in range(start, last + 1) if _busy[owner, day] < 8}
    count = min(len(free), math.ceil(total / 5))
    spent = dict.fromkeys(sorted(sorted(free, key=lambda day: (-free[day], (day + seed) % 5))[:count]), 0)
    for _ in range(total):  # 一小时一小时地放到还有空、放得最少的那天
        day = min((day for day in spent if spent[day] < free[day]), key=lambda day: spent[day], default=None)
        if day is None:
            break
        spent[day] += 1
    found, left, pool = [], hours, DATA.WORK_NOTES[role(item)]
    for n, (day, amount) in enumerate(spent.items()):
        _busy[owner, day] += amount
        left = 0 if ended and n == len(spent) - 1 else max(0, left - amount)
        # 一次做完的写做了什么，不写刚开始
        stage = pool[0 if n == 0 and (len(spent) > 1 or progress < 90) else 2 if ended and n and n == len(spent) - 1 else 1]
        written = item.get('logs', ())
        found.append((day, amount, left, written[n] if n < len(written) else stage[(seed + n) % len(stage)]))
    return found


def create_items(project, spec, flows, statuses, sprints):
    """按提出时间依次创建工作项，再重放每一条的经过，最后把时间改到对应的时刻。"""
    items, ids, plans = flatten(spec), {}, []
    for item in items:
        sprint, planned = sprints.get(item['sprint'], (None, None))
        events, progress = history(item, flows[item['kind']], planned)
        days = item['days']
        body = {
            'projectId': project, 'type': ITEM_TYPES[item['kind']], 'name': item['title'],
            'description': html(item['text']) if item.get('text') else None, 'priority': PRIORITIES[item['level']],
            'assigneeUserId': lib.user_id(item['owner']),
            'memberUserIds': [lib.user_id(user) for user in
                              dict.fromkeys([item['owner'], item['by'], *names(item.get('members'))])],
            'iterationId': sprint, 'parentId': ids.get(id(item['parent'])),
            'relatedRequirementId': ids.get(id(item['source'])),
            'defectType': CAUSES[item['cause']] if item['kind'] == '缺陷' else None,
            'startTime': at(wd(days[1]), '09:00') if len(days) > 1 else None,
            'endTime': at(wd(days[2]), '18:00') if len(days) > 2 else None,
            'estimatedHours': item['hours'], 'progress': progress,
            'fileUrls': [stored(item['owner'], item['files'])[0]] if 'files' in item else None,
            'labelIds': [LABELS[name] for name in names(item['tags'])] or None,
        }
        final = dict(body)
        for event in events:
            if event.action == 'plan':
                body['iterationId'] = None
            if event.action == 'edit':
                body.update(event.value)
        ids[id(item)] = api(item['by'], 'POST', '/pms/pm/work-item/create', body)
        plans.append((item, ids[id(item)], body, final, events))

    timeline = {}  # 工作项编号 -> 每条动态的时间
    for item, number, body, final, events in plans:
        timeline[number] = [item['at']] + [event.at for event in events
                                           for _ in range(len(event.value) if event.action == 'edit' else 1)]
        root, touched = None, item['at']
        for event in events:
            if event.action == 'plan':
                body['iterationId'] = final['iterationId']
                api(event.user, 'PUT', '/pms/pm/work-item/update-iteration', {'id': number, 'iterationId': final['iterationId']})
            elif event.action == 'move':
                api(event.user, 'PUT', '/pms/pm/work-item/update-status',
                    {'id': number, 'statusId': statuses[item['kind']][event.value]})
            elif event.action == 'edit':
                body.update({key: final[key] for key in event.value})
                api(event.user, 'PUT', '/pms/pm/work-item/update', {**body, 'id': number})
            elif event.action == 'log':
                row = api(event.user, 'POST', '/pms/pm/work-item-work-log/create', {'workItemId': number, **event.value})
                stamp('pms_work_item_work_log', row, event.at)
                continue
            else:
                root = say('/pms/pm/work-item-comment/create', {'workItemId': number}, event.value, root)
                stamp('pms_work_item_comment', root.last, event.at)
                continue
            touched = event.at
        fields = {}
        if 'life' in item:
            action, day, who = item['life']
            path, column = {'归档': ('archive', 'archive_time'), '回收': ('recycle', 'recycle_time')}[action]
            api(who, 'PUT', f'/pms/pm/work-item/{path}', params={'id': number})
            touched = tick(day, '16:20', number)
            timeline[number].append(touched)
            fields = {column: touched}
        stamp('pms_work_item', number, item['at'], touched, **fields)
        stamp('pms_work_item_member', f'work_item_id = {number}', item['at'])

    found = collections.defaultdict(list)
    for row in rows('SELECT id, work_item_id AS item FROM pms_work_item_activity WHERE project_id = %s ORDER BY id', project):
        found[row['item']].append(row['id'])
    for number, moments in timeline.items():
        check(len(found[number]) == len(moments), f'工作项 {number} 有 {len(found[number])} 条动态，推算出 {len(moments)} 条')
        for row, moment in zip(found[number], moments):
            stamp('pms_work_item_activity', row, moment)
    # 序号从 1 开始连续编，和创建顺序一致
    date_messages('pms_work_item_assigned', f'project/detail/{project}?',
                  lambda params: items[params['serialNumber'] - 1]['at'])


def date_messages(template, place, sent_at):
    """把一批站内信改到事情发生的时候；一两天内的留作未读，更早的算已读。"""
    for row in rows('SELECT id, template_params AS params FROM system_notify_message '
                    'WHERE template_code = %s AND template_params LIKE %s', template, f'%{place}%'):
        sent = sent_at(json.loads(row['params']))
        read = lib.later(sent, 15 + row['id'] * 37 % 240)
        seen = read < at(wd(-1), '09:00')
        stamp('system_notify_message', row['id'], sent, read if seen else sent,
              read_status=1 if seen else 0, read_time=read if seen else None)


Thread = collections.namedtuple('Thread', 'main speaker last')


def say(path, target, comment, thread):
    """发表一条评论或回复，返回所在的讨论，供下一条回复使用。"""
    body = {**target, 'content': comment.text}
    if comment.reply:
        body.update(mainId=thread.main, replyUserId=lib.user_id(thread.speaker))
    number = api(comment.user, 'POST', path, body)
    return Thread(thread.main if comment.reply else number, comment.user, number)


# ==================== 个人的项目列表 ====================

def arrange_projects(projects):
    """个人分组、星标，以及项目列表排序用的最近访问时间。projects 是 {名称: 编号}。"""
    for user, groups in DATA.PROJECT_GROUPS.items():
        have = {group['name']: group['id'] for group in api(user, 'GET', '/pms/pm/project-group/list')}
        for n, (name, inside) in enumerate(groups):
            if name not in have:
                have[name] = api(user, 'POST', '/pms/pm/project-group/create', {'name': name})
                stamp('pms_project_group', have[name], tick(-22, '13:40', n))
            for project in inside:
                api(user, 'PUT', '/pms/pm/project-group/move-project',
                    {'projectId': projects[project], 'groupId': have[name]})
    for user, starred in DATA.PROJECT_STARS.items():
        for project in starred:
            api(user, 'POST', '/pms/pm/project-favorite/create', params={'projectId': projects[project]})
    for table in ('group_relation', 'favorite'):
        for row in rows(f'SELECT id FROM pms_project_{table} WHERE project_id IN %s', tuple(projects.values())):
            stamp(f'pms_project_{table}', row['id'], tick(-21, '14:10', row['id']))
    for n, project in enumerate(DATA.RECENT_PROJECTS):
        sql('UPDATE pms_project SET access_time = %s, update_time = update_time WHERE id = %s',
            NOW - dt.timedelta(minutes=9 + 47 * n), projects[project])


# ==================== 知识库 ====================

def cover_png(main, light, accent):
    """知识库封面：浅色底上一本打开的书。"""
    boxes = [(52, 44, 156, 180, main), (164, 44, 268, 180, '#FFFFFF'), (232, 44, 248, 92, accent)]
    boxes += [(68, 64 + 22 * n, 140 - 12 * (n % 3), 70 + 22 * n, light) for n in range(5)]
    boxes += [(180, 108 + 22 * n, 252 - 16 * (n % 2), 114 + 22 * n, light) for n in range(3)]
    return png(320, 224, light, boxes)


def cover(name, colors):
    return lib.upload('admin', f'{name}封面.png', cover_png(*colors), UPLOADS)


def create_library_templates():
    for name, text, status, order, colors, docs in DATA.LIBRARY_TEMPLATES:
        number = api('admin', 'POST', '/pms/kb/library-template/create', {
            'name': name, 'description': text, 'status': status, 'sort': order, 'coverUrl': cover(name, colors),
            'documents': [{'title': title, 'content': html(content)} for title, content in docs]})
        stamp('pms_knowledge_library_template', number, tick(-118, '15:20', order), tick(-58, '16:05', order))


def create_library(spec, order):
    """创建知识库和里面的全部内容，返回 {名称: (对象类型, 编号)}。"""
    owner, begun = spec['owner'], tick(spec['day'], '10:40', order)
    library = api(owner, 'POST', '/pms/kb/library/create', {
        'name': spec['name'], 'description': spec['text'], 'openStatus': spec['open'],
        'coverUrl': cover(spec['name'], spec['colors'])})
    members = [{'userId': lib.user_id(user), 'level': level}
               for level, users in ((LIBRARY_ADMIN, spec['admins']), (LIBRARY_MEMBER, spec['users'])) for user in names(users)]
    members += [{'deptId': lib.dept_id(name), 'level': LIBRARY_MEMBER} for name in spec['depts']]
    api(owner, 'PUT', '/pms/kb/library-member/update-list', {'libraryId': library, 'members': members})
    stamp('pms_knowledge_library', library, begun)
    stamp('pms_knowledge_library_member', f'library_id = {library}', begun)

    places = {spec['name']: (LIBRARY, library)}
    for doc in spec['root']:
        places[doc['title']] = create_document(library, 0, doc, places)
    for n, plan in enumerate(spec['folders']):
        folder = create_folder(library, owner, plan, begun + dt.timedelta(minutes=12 + 6 * n))
        places[plan['name']] = (FOLDER, folder)
        for doc in plan['docs']:
            places[doc['title']] = create_document(library, folder, doc, places)
    for item in spec['bin']:
        recycle(library, owner, item, places)
    if 'gone' in spec:
        day, who = spec['gone']
        api(who, 'DELETE', '/pms/kb/library/delete', {'id': library})
        gone = tick(day, '16:35', order)
        stamp('pms_knowledge_library', library, begun, gone, delete_time=gone)
        stamp('pms_knowledge_recycle_record', f'library_id = {library}', gone, delete_time=gone)
        for table in ('folder', 'document'):
            _changes.append(f'UPDATE pms_knowledge_{table} SET delete_time = {lib.quote(gone)}, update_time = update_time '
                            f'WHERE library_id = {library}')
    stamp('pms_knowledge_content_permission', f'library_id = {library}', begun)
    stamp('pms_knowledge_content_permission_member',
          f'permission_id IN (SELECT id FROM pms_knowledge_content_permission WHERE library_id = {library})', begun)
    return places


def create_folder(library, user, plan, created):
    folder = api(user, 'POST', '/pms/kb/folder/create', {'libraryId': library, 'parentId': 0, 'title': plan['name']})
    stamp('pms_knowledge_folder', folder, created)
    if 'edit' in plan or 'only' in plan:  # 目录默认是“所有人仅预览”
        permission = one('SELECT permission_id AS id FROM pms_knowledge_folder WHERE id = %s', folder)['id']
        api(user, 'PUT', '/pms/kb/content-permission/update', {
            'id': permission, 'openStatus': 'only' not in plan, 'openLevel': CAN_EDIT if 'edit' in plan else CAN_PREVIEW,
            'members': [{'userId': lib.user_id(name), 'level': level} for name, level in plan.get('only', {}).items()]})
    return folder


def create_document(library, folder, spec, places):
    """创建一篇文档和它的标签、点赞、评论、分享，返回 (对象类型, 编号)。"""
    author, (first, last), seed = spec['author'], spec['days'], sum(map(ord, spec['title']))
    written = tick(first, ('09:50', '10:40', '14:10', '16:20')[seed % 4], seed)
    updated = max(tick(last, ('11:10', '14:45', '16:50')[seed % 3], seed), written + dt.timedelta(minutes=38))
    body = {'libraryId': library, 'folderId': folder, 'parentId': 0, 'title': dates(spec['title']),
            'type': DOCUMENT, 'content': html(spec['text'])}
    if 'under' in spec:
        body.update(folderId=0, parentId=places[spec['under']][1])
    if 'file' in spec:
        url, size = stored(author, spec['file'])
        body.update(type=FILE, content=url, fileType=spec['file'].rsplit('.', 1)[1], fileSize=size)
    number = api(author, 'POST', '/pms/kb/document/create', body)
    if spec['tags']:
        api(author, 'PUT', '/pms/kb/document/update', {'id': number, 'labelIds': [DOC_LABELS[name] for name in names(spec['tags'])]})
    stamp('pms_knowledge_document', number, written, updated)

    for n, user in enumerate(names(spec.get('likes'))):
        api(user, 'POST', '/pms/kb/document-like/create', params={'documentId': number})
        # 入职较晚的同事也看过早期的文档，点赞时间从四十个工作日前算起
        liked = min(tick(min(max(first, -40) + 1 + 2 * n, 0), '13:35', seed + 5 * n), NOW)
        stamp('pms_knowledge_document_like', f'document_id = {number} AND user_id = {lib.user_id(user)}', liked)
    thread = None
    for comment in talk(spec.get('say')):
        check(comment.day >= first, f'{spec["title"]}：评论早于文档创建')
        thread = say('/pms/kb/document-comment/create', {'documentId': number}, comment, thread)
        stamp('pms_knowledge_document_comment', thread.last, min(at(wd(comment.day), comment.clock), NOW))
    if 'share' in spec:
        shared = updated + dt.timedelta(minutes=9)
        token = api(author, 'POST', '/pms/kb/document-share/open', {
            'documentId': number, 'shareUserIds': [lib.user_id(user) for user in names(spec['share'])]})['token']
        stamp('pms_knowledge_document_share', f'document_id = {number}', shared)
        date_messages('pms_knowledge_document_shared', token, lambda _: shared)
    return body['type'], number


def recycle(library, owner, item, places):
    """建好再移进回收站的目录或文档。"""
    day, who = item['bin']
    gone = tick(day, '15:25', len(places))
    if 'docs' in item:
        number = create_folder(library, owner, item, tick(item['docs'][0]['days'][0], '09:30'))
        docs = [create_document(library, number, doc, places)[1] for doc in item['docs']]
        api(who, 'DELETE', '/pms/kb/folder/delete', {'id': number})
        _changes.append(f'UPDATE pms_knowledge_folder SET delete_time = {lib.quote(gone)}, update_time = {lib.quote(gone)} '
                        f'WHERE id = {number}')
        kind = FOLDER
    else:
        kind, number = create_document(library, 0, item, places)
        docs = [number]
        api(who, 'DELETE', '/pms/kb/document/delete', {'id': number})
    _changes.append(f'UPDATE pms_knowledge_document SET delete_time = {lib.quote(gone)}, update_time = {lib.quote(gone)} '
                    f'WHERE id IN {lib.quote(tuple(docs))}')
    stamp('pms_knowledge_recycle_record', f'type = {kind} AND entity_id = {number}', gone, delete_time=gone)


def arrange_libraries(places):
    """个人分组、关注和最近浏览。places 是 {名称: (对象类型, 编号)}。"""
    for user, groups in DATA.LIBRARY_GROUPS.items():
        have = {group['name']: group['id'] for group in api(user, 'GET', '/pms/kb/group/list')}
        for n, (name, inside) in enumerate(groups):
            if name not in have:
                have[name] = api(user, 'POST', '/pms/kb/group/create', {'name': name})
                stamp('pms_knowledge_group', have[name], tick(-19, '13:20', n))
            for library in inside:
                api(user, 'PUT', '/pms/kb/group/move', {'libraryId': places[library][1], 'groupId': have[name]})
        stamp('pms_knowledge_group_relation', f'user_id = {lib.user_id(user)}', tick(-19, '13:35'))
    for user, starred in DATA.FAVORITES.items():
        for n, name in enumerate(starred):
            kind, number = places[name]
            api(user, 'POST', '/pms/kb/favorite/create', {'type': kind, 'entityId': number})
            stamp('pms_knowledge_favorite', f'user_id = {lib.user_id(user)} AND type = {kind} AND entity_id = {number}',
                  min(tick(-1 - 2 * n, '17:10', n), NOW))
    for user, text in DATA.VIEWS.items():
        lines = [line.strip().split(' ', 2) for line in text.split('\n') if line.strip()]
        for n, (day, clock, name) in enumerate(lines):
            kind, number = places[name]
            path = '/pms/kb/folder/get' if kind == FOLDER else '/pms/kb/document/get'
            api(user, 'GET', path, {'id': number, 'view': True})
            # 今天还没到的时刻往前收，保持先后顺序
            seen = min(at(wd(int(day)), clock), NOW - dt.timedelta(minutes=4 * (len(lines) - n)))
            stamp('pms_knowledge_view_record', f'user_id = {lib.user_id(user)} AND type = {kind} AND entity_id = {number}', seen)


def run(ctx):
    clean()
    LABELS.update(ensure_labels('/pms/pm/work-item-label', 'pms_work_item_label', DATA.LABELS))
    DOC_LABELS.update(ensure_labels('/pms/kb/document-label', 'pms_knowledge_document_label', DATA.DOC_LABELS))
    create_templates()
    projects = {}
    for order, spec in enumerate(DATA.PROJECTS):
        projects[spec['name']] = create_project(spec, order)
        flush()
    arrange_projects(projects)
    flush()
    count = one('''SELECT COUNT(*) AS items, SUM(type = 2) AS needs, SUM(type = 3) AS tasks, SUM(type = 4) AS bugs
                   FROM pms_work_item WHERE project_id IN %s''', tuple(projects.values()))
    log(f'项目 {len(projects)} 个，工作项 {count["items"]} 条（需求 {count["needs"]}、任务 {count["tasks"]}、缺陷 {count["bugs"]}）')

    create_library_templates()
    places = {}
    for order, spec in enumerate(DATA.LIBRARIES):
        places.update(create_library(spec, order))
    arrange_libraries(places)
    flush()
    log(f'知识库 {len(DATA.LIBRARIES)} 个，文档和文件 {sum(kind in (DOCUMENT, FILE) for kind, _ in places.values())} 篇')
