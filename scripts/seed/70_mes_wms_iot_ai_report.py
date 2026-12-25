"""制造、仓储、物联网、AI、报表的演示数据。

每部分一个文件，名字带连字符，run.py 不会把它们当成独立模块：

    data/mes.py      制造：一家小型硬件试制车间六周的物料、工单、报工、检验和仓储单据
    data/wms.py      仓储：三个仓库的入库、出库、移库、盘库，库存由单据推算
    data/iot.py      物联网：产品、设备走接口，属性历史走模块自己的消息通道
    data/ai.py       智能助手：模型不带密钥；会话、创作记录是历史快照，工作流走接口并真实运行
                        （内容在 -text、-work 两个文件里，配图、短片、配乐由 -media 画出来）
    data/report.py   报表：数据源、数据集、看板、文档、打印模板、分享（版面在 data/report_design.py）

重跑规则：
- 制造、仓储、智能助手的行由脚本自己分配编号，全部在 1～OWNED 之间；重跑先删掉这一段再写，
  使用者自己新建的行从 OWNED + 1 开始，不受影响。
- 物联网、报表通过接口创建，按标识识别：物联网已存在的沿用，报表内容变了才更新。报表的数字取自
  制造、仓储、物联网、进销存已有的数据，所以排在最后。
- 某个模块里已经有数据、却不是脚本写的，这个模块整个跳过。

只想跑其中几部分：SEED_PARTS=mes,ai python3 scripts/seed/run.py mes_wms_iot_ai_report
"""
import collections
import datetime as dt
import importlib.util
import json
import os
import pathlib
import random
import types

import lib

OWNED = 10000  # 编号不大于它的行归脚本
PARTS = ('mes', 'wms', 'iot', 'ai', 'report')

_real = dt.datetime.now().replace(microsecond=0)
NOW = _real if lib.today() == _real.date() else lib.at(lib.today(), '18:00')  # 晚于它的事情不写
BASE = lib.workdays(1)[0]  # 今天；周末、节假日时是最近一个工作日


def wd(offset):
    """相对最近工作日的第几个工作日：0 是今天，-1 是上一个工作日。"""
    return lib.next_workday(BASE, offset) if offset else BASE


def when(offset, clock):
    """第几个工作日的几点。"""
    return lib.at(wd(offset), clock)


class Book:
    """内存账本：编号从 1 连续分配，写库之前就能互相引用；最后按表整批写入。"""

    def __init__(self, prefix):
        self.prefix, self.rows = prefix, collections.OrderedDict()

    def add(self, table, at, by='admin', **fields):
        """登记一行并返回它。下划线开头的键只在脚本里用，不写库。"""
        rows = self.rows.setdefault(self.prefix + table, [])
        user = str(lib.user_id(by))
        row = {'id': len(rows) + 1, 'creator': user, 'updater': user, 'create_time': at, 'update_time': at, **fields}
        rows.append(row)
        return row

    @staticmethod
    def touch(row, at, by=None, **fields):
        """修改一行，同时更新修改时间和修改人。"""
        row.update(fields, update_time=at)
        if by:
            row['updater'] = str(lib.user_id(by))
        return row

    def of(self, table):
        return self.rows.get(self.prefix + table, [])

    def verify(self):
        """写库之前核对表名、列名、长度和编号段，免得写到一半才报错；不能为空的列没有值时，填表定义的默认值。"""
        filled = {'creator', 'updater', 'create_time', 'update_time', 'tenant_id', 'deleted'}  # lib.insert 会补
        columns = collections.defaultdict(dict)
        for row in lib.rows('SELECT table_name AS t, column_name AS c, is_nullable AS n, column_default AS d, character_maximum_length AS m '
                            'FROM information_schema.columns WHERE table_schema = %s AND table_name IN %s', lib.DB['name'], tuple(self.rows)):
            columns[row['t']][row['c']] = (row['n'] == 'YES', row['d'], int(row['m'] or 0))
        problems = []
        for table, rows in self.rows.items():
            known = columns[table]
            if not known or len(rows) >= OWNED:
                problems.append(f'{table}：{"超出脚本的编号段" if known else "没有这张表"}')
            unknown = {key for row in rows for key in row if key[0] != '_'} - set(known) - filled
            if unknown:
                problems.append(f'{table}：没有这些列 {sorted(unknown)}')
            names = {key for row in rows for key in row} & set(known)
            for name, (empty, default, longest) in known.items():
                if name in filled or name not in names and (empty or default is not None):
                    continue
                for row in rows:
                    value = row.get(name)
                    if value is None and not empty and default is not None:
                        row[name] = int(str(default)[2:-1], 2) if str(default).startswith("b'") else default
                    elif value is None and not empty:
                        problems.append(f'{table}.{name}：不能为空（{row["id"]} 号）')
                        break
                    elif longest and value is not None:
                        text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False) if isinstance(value, (list, dict)) else str(value)
                        if len(text) > longest:
                            problems.append(f'{table}.{name}：最长 {longest}，{row["id"]} 号有 {len(text)}')
                            break
        lib.check(not problems, '数据和表对不上：\n  ' + '\n  '.join(problems))

    def save(self):
        """写库，返回 {表: 行数}。"""
        for table, rows in self.rows.items():
            for start in range(0, len(rows), 400):
                known = lib._columns(table)
                lib.insert(table, [{k: v for k, v in row.items() if k in known} for row in rows[start:start + 400]])
        return {table: len(rows) for table, rows in self.rows.items()}


def tables(prefix):
    """某个前缀下的全部表。"""
    return [row['name'] for row in lib.rows(
        'SELECT table_name AS name FROM information_schema.tables WHERE table_schema = %s AND table_name LIKE %s '
        'ORDER BY table_name', lib.DB['name'], prefix.replace('_', '\\_') + '%')]


def foreign(names, mark):
    """这些表里有数据、但找不到脚本的标记行：说明是别人写的，不能清。mark 是查询标记行的语句。"""
    if lib.one(mark):
        return False
    counts = lib.one('SELECT ' + ' + '.join(f'(SELECT COUNT(*) FROM `{name}`)' for name in names) + ' AS n')
    return counts['n'] > 0


def reset(names, keep=None):
    """删掉脚本上次写入的行。keep：{表: 附加条件}，满足条件的行不是脚本写的，保留。"""
    keep = keep or {}
    lib.sql(';\n'.join(f'DELETE FROM `{name}` WHERE id <= {OWNED}' + (f' AND NOT ({keep[name]})' if name in keep else '')
                       for name in names))


def reserve(names):
    """以后新建的行从 OWNED + 1 开始编号，和脚本的编号段分开。"""
    lib.sql(';\n'.join(f'ALTER TABLE `{name}` AUTO_INCREMENT = {OWNED + 1}' for name in names))


def dice(name):
    """固定种子的随机数，每次执行结果一样。"""
    return random.Random(f'worktocompany-{name}')


def load(name):
    """载入 data/<名称>.py。"""
    path = pathlib.Path(__file__).resolve().parent / 'data' / f'{name}.py'
    spec = importlib.util.spec_from_file_location(f'seed_70_{name}', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run(ctx):
    kit = types.SimpleNamespace(**{name: globals()[name] for name in (
        'OWNED', 'NOW', 'BASE', 'wd', 'when', 'Book', 'tables', 'foreign', 'reset', 'reserve', 'dice', 'load')})
    wanted = [name for name in os.environ.get('SEED_PARTS', '').split(',') if name] or PARTS
    for name in PARTS:
        if name in wanted:
            load(name).run(ctx, kit)
