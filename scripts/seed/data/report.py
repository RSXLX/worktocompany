"""报表：数据源、数据集、看板、文档、打印模板、分享、GoView 项目、UReport 模板。

- 数字取自库里已有的生产、仓储、设备、销售数据，整理成小的 JSON 文件传到文件服务，数据集用 HTTP 方式读取，
  所以报表打开时不依赖外部系统，也不需要在数据源里写数据库口令。商城商品那一个数据集直接读商城的公开接口。
- 直连数据库的四个数据源是停用的登记，地址是示例域名，没有口令。
- 全部走接口，按编码识别：没有就新建，内容变了才更新。版面在 data/report_design.py。
"""
import collections
import hashlib
import json
import re
import urllib.parse
import urllib.request

import lib

FOLDER = 'report/data'
MADE, FACE, CARE, TRADE = '生产制造', '仓储物流', '设备物联', '经营分析'


def number(value, digits=0):
    """数据库返回的小数是文本，换成整数或保留几位的小数。"""
    result = round(float(value or 0), digits)
    return int(result) if digits == 0 else result


def short(day):
    return str(day)[5:10]


class Facts:
    """各数据集的内容，全部从库里现查。"""

    def __init__(self, kit):
        self.now, self.month = kit.NOW, kit.BASE.replace(day=1)
        self.last = lib.at(kit.BASE, '23:59')

    def collect(self):
        return {name[2:]: getattr(self, name)() for name in dir(self) if name.startswith('f_')}

    # ---------- 生产 ----------

    def f_mes_output(self):
        rows = lib.rows('''SELECT DATE(feedback_time) AS d, SUM(feedback_quantity) AS qty, SUM(qualified_quantity) AS ok, SUM(unqualified_quantity) AS ng
                           FROM mes_pro_feedback WHERE deleted = 0 AND feedback_time <= %s GROUP BY 1 ORDER BY 1 DESC LIMIT 14''', self.last)
        return [{'day': short(row['d']), 'qty': number(row['qty']), 'ok': number(row['ok']), 'ng': number(row['ng']),
                 'rate': number(100 * float(row['ok']) / max(1.0, float(row['ok']) + float(row['ng'])), 1)} for row in reversed(rows)]

    def f_mes_kpi(self):
        made = lib.one('''SELECT SUM(feedback_quantity) AS qty, SUM(qualified_quantity) AS ok, SUM(unqualified_quantity) AS ng
                          FROM mes_pro_feedback WHERE deleted = 0 AND feedback_time BETWEEN %s AND %s''', self.month, self.last)
        checks = sum(lib.one(f'SELECT COUNT(*) AS n FROM mes_qc_{kind} WHERE deleted = 0 AND inspect_date BETWEEN %s AND %s', self.month, self.last)['n']
                     for kind in ('iqc', 'ipqc', 'oqc', 'rqc'))
        ok, ng = float(made['ok'] or 0), float(made['ng'] or 0)
        return [{'qty': number(made['qty']), 'ok': number(ok), 'ng': number(ng), 'rate': number(100 * ok / max(1.0, ok + ng), 1),
                 'doing': lib.one('SELECT COUNT(*) AS n FROM mes_pro_work_order WHERE deleted = 0 AND status = 1')['n'], 'checks': checks,
                 'period': f'{self.month} 至 {self.last.date()}'}]

    def f_mes_state(self):
        rows = lib.rows('SELECT status, COUNT(*) AS n FROM mes_pro_work_order WHERE deleted = 0 GROUP BY 1 ORDER BY 1')
        return [{'name': {0: '草稿', 1: '生产中', 2: '已完成', 3: '已取消'}[row['status']], 'value': row['n']} for row in rows]

    def f_mes_order(self):
        rows = lib.rows('''SELECT o.code, i.name, o.quantity AS plan, o.quantity_produced AS done, o.request_date AS due FROM mes_pro_work_order o
                           JOIN mes_md_item i ON i.id = o.product_id WHERE o.deleted = 0 AND o.status = 1 ORDER BY o.request_date, o.id LIMIT 12''')
        return [{'code': row['code'], 'product': row['name'], 'plan': number(row['plan']), 'done': number(row['done']),
                 'progress': f'{min(100, number(100 * float(row["done"] or 0) / max(1.0, float(row["plan"]))))}%', 'due': str(row['due'])[:10]} for row in rows]

    def f_mes_process(self):
        rows = lib.rows('''SELECT p.name, SUM(f.feedback_quantity) AS qty FROM mes_pro_feedback f JOIN mes_pro_process p ON p.id = f.process_id
                           WHERE f.deleted = 0 AND f.feedback_time BETWEEN %s AND %s GROUP BY 1 ORDER BY 2 DESC LIMIT 7''', self.month, self.last)
        return [{'name': row['name'], 'qty': number(row['qty'])} for row in rows]

    # ---------- 仓储 ----------

    def f_wms_stock(self):
        rows = lib.rows('''SELECT k.code, i.name, k.name AS spec, w.name AS warehouse, i.unit, s.quantity AS qty, k.cost_price AS price
                           FROM wms_inventory s JOIN wms_item_sku k ON k.id = s.sku_id JOIN wms_item i ON i.id = k.item_id JOIN wms_warehouse w ON w.id = s.warehouse_id
                           WHERE s.deleted = 0 AND s.quantity > 0 ORDER BY w.sort, w.id, i.id, k.id''')
        return [{'code': row['code'], 'name': row['name'], 'spec': row['spec'], 'warehouse': row['warehouse'], 'unit': row['unit'], 'qty': number(row['qty']),
                 'price': number(row['price'], 2), 'amount': number(float(row['qty']) * float(row['price'] or 0), 2)} for row in rows]

    def f_wms_kpi(self):
        stock = self.f_wms_stock()
        flow = lib.one('''SELECT SUM(IF(order_type = 1, quantity, 0)) AS i, -SUM(IF(order_type = 2, quantity, 0)) AS o
                          FROM wms_inventory_history WHERE deleted = 0 AND create_time BETWEEN %s AND %s''', self.month, self.last)
        return [{'qty': sum(row['qty'] for row in stock), 'kinds': len({row['code'] for row in stock}), 'in_qty': number(flow['i']), 'out_qty': number(flow['o']),
                 'amount': number(sum(row['amount'] for row in stock)), 'day': str(self.last.date())}]

    def f_wms_flow(self):
        rows = lib.rows('''SELECT DATE(create_time) AS d, SUM(IF(order_type = 1, quantity, 0)) AS i, -SUM(IF(order_type = 2, quantity, 0)) AS o
                           FROM wms_inventory_history WHERE deleted = 0 AND order_type IN (1, 2) AND create_time <= %s GROUP BY 1 ORDER BY 1 DESC LIMIT 12''', self.last)
        return [{'day': short(row['d']), 'in_qty': number(row['i']), 'out_qty': number(row['o'])} for row in reversed(rows)]

    def f_wms_share(self):
        total = collections.Counter()
        for row in self.f_wms_stock():
            total[row['warehouse']] += row['qty']
        return [{'name': name, 'value': value} for name, value in total.most_common()]

    def f_wms_ship(self):
        rows = lib.rows('''SELECT o.no, o.order_time AS t, w.name, o.total_quantity AS qty, o.biz_order_no AS biz FROM wms_shipment_order o
                           JOIN wms_warehouse w ON w.id = o.warehouse_id WHERE o.deleted = 0 AND o.order_time <= %s ORDER BY o.order_time DESC, o.id DESC LIMIT 12''', self.now)
        return [{'no': row['no'], 'time': str(row['t'])[5:16], 'warehouse': row['name'], 'qty': number(row['qty']), 'biz': row['biz'] or '—'} for row in rows]

    # ---------- 设备 ----------

    def f_iot_device(self):
        rows = lib.rows('''SELECT p.name, SUM(d.state = 1) AS online, SUM(d.state = 2) AS offline, SUM(d.state = 0) AS inactive
                           FROM iot_device d JOIN iot_product p ON p.id = d.product_id WHERE d.deleted = 0 GROUP BY p.id, p.name ORDER BY COUNT(*) DESC, p.id''')
        return [{'name': row['name'].split(' ')[0], 'online': number(row['online']), 'offline': number(row['offline']), 'inactive': number(row['inactive'])} for row in rows]

    def f_iot_state(self):
        devices = self.f_iot_device()
        return [{'name': name, 'value': sum(row[key] for row in devices)} for name, key in (('在线', 'online'), ('离线', 'offline'), ('未激活', 'inactive'))]

    def f_iot_kpi(self):
        online, offline, inactive = (row['value'] for row in self.f_iot_state())
        alerts = lib.one('SELECT COUNT(*) AS n, SUM(process_status = 0) AS w FROM iot_alert_record WHERE deleted = 0 AND create_time >= %s', lib.day(-30))
        return [{'total': online + offline + inactive, 'online': online, 'rate': number(100 * online / max(1, online + offline + inactive), 1),
                 'alerts': alerts['n'], 'waiting': number(alerts['w']), 'day': str(self.now.date())}]

    def f_iot_alert(self):
        rows = lib.rows('''SELECT r.create_time AS t, d.nickname, d.device_name, r.config_name, r.config_level, r.process_status FROM iot_alert_record r
                           JOIN iot_device d ON d.id = r.device_id WHERE r.deleted = 0 ORDER BY r.create_time DESC LIMIT 12''')
        return [{'time': str(row['t'])[5:16], 'device': row['nickname'] or row['device_name'], 'name': row['config_name'], 'level': row['config_level'],
                 'status': int(row['process_status'])} for row in rows]

    # ---------- 销售 ----------

    def f_erp_month(self):
        rows = lib.rows('''SELECT DATE_FORMAT(order_time, '%%Y-%%m') AS m, COUNT(*) AS n, SUM(total_price) AS p FROM erp_sale_order
                           WHERE deleted = 0 AND status = 20 AND order_time <= %s GROUP BY 1 ORDER BY 1 DESC LIMIT 12''', self.now)
        return [{'month': row['m'], 'orders': row['n'], 'amount': number(row['p'], 2), 'wan': number(float(row['p']) / 10000, 1),
                 'average': number(float(row['p']) / row['n'], 2)} for row in reversed(rows)]

    def f_erp_kpi(self):
        months = {row['month']: row for row in self.f_erp_month()}
        now = months.get(f'{self.month:%Y-%m}', {'amount': 0, 'orders': 0, 'average': 0})
        year = lib.one('SELECT SUM(total_price) AS p FROM erp_sale_order WHERE deleted = 0 AND status = 20 AND YEAR(order_time) = %s', self.month.year)
        return [{'month': number(now['amount']), 'orders': now['orders'], 'year': number(year['p']), 'average': number(now['average'])}]

    def f_erp_category(self):
        rows = lib.rows('''SELECT c.name, SUM(i.total_price) AS p FROM erp_sale_order_items i JOIN erp_sale_order o ON o.id = i.order_id
                           JOIN erp_product p ON p.id = i.product_id JOIN erp_product_category c ON c.id = p.category_id
                           WHERE i.deleted = 0 AND o.deleted = 0 AND o.status = 20 AND YEAR(o.order_time) = %s GROUP BY 1 ORDER BY 2 DESC''', self.month.year)
        rows = [{'name': row['name'], 'value': number(row['p'])} for row in rows]
        return rows[:5] + ([{'name': '其他', 'value': sum(row['value'] for row in rows[5:])}] if rows[5:] else [])

    def f_erp_customer(self):
        rows = lib.rows('''SELECT c.name, SUM(o.total_price) AS p FROM erp_sale_order o JOIN erp_customer c ON c.id = o.customer_id
                           WHERE o.deleted = 0 AND o.status = 20 AND YEAR(o.order_time) = %s GROUP BY 1 ORDER BY 2 DESC LIMIT 7''', self.month.year)
        return [{'name': row['name'].replace('有限公司', '')[:9], 'wan': number(float(row['p']) / 10000, 1)} for row in rows]

    def f_erp_order(self):
        rows = lib.rows('''SELECT o.no, o.order_time AS t, c.name, o.total_count AS n, o.total_price AS p FROM erp_sale_order o
                           JOIN erp_customer c ON c.id = o.customer_id WHERE o.deleted = 0 AND o.status = 20 ORDER BY o.order_time DESC, o.id DESC LIMIT 12''')
        return [{'no': row['no'], 'day': str(row['t'])[:10], 'customer': row['name'], 'count': number(row['n']), 'amount': f'{float(row["p"]):,.2f}'} for row in rows]

    # ---------- 打印用 ----------

    def f_prt_sale_out(self):
        """最近一张至少三行明细的销售出库单，表头字段每行都带。"""
        order = lib.one('''SELECT o.id, o.no, o.out_time AS t, o.total_price AS p, c.name, u.nickname FROM erp_sale_out o JOIN erp_customer c ON c.id = o.customer_id
                           LEFT JOIN system_users u ON u.id = o.sale_user_id WHERE o.deleted = 0 AND o.status = 20
                           AND (SELECT COUNT(*) FROM erp_sale_out_items i WHERE i.out_id = o.id AND i.deleted = 0) >= 3 ORDER BY o.out_time DESC, o.id DESC LIMIT 1''')
        rows = lib.rows('''SELECT p.name, p.standard, n.name AS unit, i.count, i.product_price AS price, i.total_price AS amount FROM erp_sale_out_items i
                           JOIN erp_product p ON p.id = i.product_id LEFT JOIN erp_product_unit n ON n.id = i.product_unit_id
                           WHERE i.deleted = 0 AND i.out_id = %s ORDER BY i.id''', order['id']) if order else []
        return [{'no': order['no'], 'customer': order['name'], 'day': str(order['t'])[:10], 'keeper': order['nickname'] or '', 'total': f'{float(order["p"]):,.2f}',
                 'product': row['name'], 'spec': row['standard'] or '', 'unit': row['unit'], 'count': number(row['count']), 'price': f'{float(row["price"]):,.2f}',
                 'amount': f'{float(row["amount"]):,.2f}'} for row in rows]

    def f_prt_item(self):
        rows = lib.rows('''SELECT i.code, i.name, i.specification AS spec, u.name AS unit FROM mes_md_item i JOIN mes_md_unit_measure u ON u.id = i.unit_measure_id
                           WHERE i.deleted = 0 AND i.status = 0 ORDER BY i.id LIMIT 8''')
        return [{'code': row['code'], 'name': row['name'], 'spec': re.split('[，,/（]', row['spec'] or '')[0].strip()[:14], 'unit': row['unit']} for row in rows]

    def f_prt_device(self):
        rows = lib.rows('''SELECT p.name, d.serial_number AS sn, d.device_name, d.active_time AS t FROM iot_device d JOIN iot_product p ON p.id = d.product_id
                           WHERE d.deleted = 0 AND d.active_time IS NOT NULL ORDER BY d.id LIMIT 8''')
        return [{'product': row['name'], 'model': row['name'].split(' ')[0], 'serial': row['sn'] or row['device_name'], 'day': str(row['t'])[:10]} for row in rows]


TOP = '''function dataTransform(data) {
  // 同一种物料合并各规格、各仓库的数量，取最多的八种
  var total = {}, result = [];
  for (var i = 0; i < data.length; i++) {
    total[data[i].name] = (total[data[i].name] || 0) + Number(data[i].qty);
  }
  for (var name in total) {
    result.push({ name: name, qty: total[name] });
  }
  result.sort(function (a, b) { return b.qty - a.qty; });
  return result.slice(0, 8);
}'''
GOODS = '''function dataTransform(data) {
  // 商城接口的金额单位是分
  var list = data[0].data.list, result = [];
  for (var i = 0; i < list.length; i++) {
    result.push({ name: list[i].name, price: list[i].price / 100, stock: list[i].stock, sales: list[i].salesCount });
  }
  return result;
}'''
LEVELS = {'level': {'1': '提示', '3': '警告', '5': '严重'}, 'status': {'0': '待处理', '1': '已处理'}}

# 编码、名称、说明、创建于多少个工作日前；数据来自同名的 Facts 方法
FILE_SETS = [
    ('mes_output', '车间日报工汇总', '按天汇总报工数、合格数、不良数，最近 14 个生产日', 30),
    ('mes_kpi', '生产关键指标', '本月报工数、合格率、在制工单、检验单，只有一行', 30),
    ('mes_state', '工单状态分布', '按状态统计工单张数', 30),
    ('mes_order', '在制工单进度', '计划数、已完成、进度和要求完成日期', 30),
    ('mes_process', '工序报工排行', '本月各工序的报工数，从多到少', 29),
    ('wms_stock', '库存明细', '按仓库和规格列出在库数量、成本单价和金额', 27),
    ('wms_kpi', '仓储关键指标', '库存总数量、在库规格数、本月入库和出库，只有一行', 27),
    ('wms_flow', '出入库日汇总', '按天汇总入库、出库数量，不含移库和盘库', 27),
    ('wms_share', '各仓库存占比', '按仓库汇总在库数量', 26),
    ('wms_ship', '近期出库单', '最近 12 张出库单', 26),
    ('iot_kpi', '设备关键指标', '接入、在线、告警数量，只有一行', 22),
    ('iot_device', '各产品设备在线情况', '按产品统计在线、离线、未激活的台数', 22),
    ('iot_state', '设备状态分布', '全部设备按状态统计', 22),
    ('iot_alert', '最近设备告警', '最近 12 条告警，级别和处理状态用字典转成文字', 21),
    ('erp_kpi', '销售关键指标', '本月订单额、订单数、今年累计，只有一行', 18),
    ('erp_month', '月度订单额', '最近 12 个月已审核销售订单的张数和金额', 18),
    ('erp_category', '订单额按品类', '今年已审核订单按产品分类汇总，第六名以后合并为其他', 18),
    ('erp_customer', '客户订单额排行', '今年订单额最高的七家客户', 17),
    ('erp_order', '最新销售订单', '最近 12 张已审核的销售订单', 17),
    ('prt_sale_out', '销售出库单打印数据', '一张出库单，每行明细都带表头字段', 12),
    ('prt_item', '物料标签打印数据', '物料编码、名称、规格、单位，每行一张标签', 12),
    ('prt_device', '设备铭牌打印数据', '产品、型号、序列号、检验日期，每行一张铭牌', 11),
]


def fit(limit, full, small):
    """列放得下就用完整版，放不下用精简版。"""
    lib.check(limit >= len(small), f'精简版有 {len(small)} 个字符，超过列宽 {limit}')
    return full if len(full) <= limit else small


class Seeder:
    def __init__(self, kit):
        self.kit, self.design, self.facts = kit, kit.load('report_design'), Facts(kit).collect()
        self.width = {(row['t'], row['c']): int(row['m']) for row in lib.rows(
            '''SELECT table_name AS t, column_name AS c, character_maximum_length AS m FROM information_schema.columns
               WHERE table_schema = %s AND table_name LIKE 'report\\_%%' AND character_maximum_length IS NOT NULL''', lib.DB['name'])}
        self.files, self.total = {}, collections.Counter()

    def go(self):
        narrow = [name for name, column in (('报表内容', ('report_aj_report', 'content')), ('UReport 模板', ('report_ureport_file', 'content'))) if self.width[column] < 4096]
        self.upload()
        self.sources()
        self.data_sets()
        self.boards()
        self.documents()
        self.prints()
        self.shares()
        self.projects()
        self.ureports()
        self.sweep()
        lib.log(f'报表：{self.total["source"]} 个数据源、{self.total["set"]} 个数据集、{self.total["report"]} 张报表、{self.total["share"]} 个分享、'
                f'{self.total["project"]} 个 GoView 项目、{self.total["ureport"]} 个 UReport 模板'
                + (f'；{"、".join(narrow)}列只有 255 个字符，先存精简版，列加宽后重跑会换成完整版' if narrow else ''))

    # ---------- 数据文件 ----------

    def upload(self):
        """每个数据集一个 JSON 文件，文件名带内容摘要：内容没变就沿用上次上传的。"""
        known = {row['name']: row for row in lib.rows('SELECT id, name, url FROM infra_file WHERE deleted = 0 AND path LIKE %s', FOLDER + '/%')}
        self.used, self.known = set(), known
        for code, rows in self.facts.items():
            lib.check(rows, f'{code} 没有数据：先执行它所依赖的模块')
            content = json.dumps(rows, ensure_ascii=False)
            name = f'{code}-{hashlib.md5(content.encode()).hexdigest()[:8]}.json'
            if name not in known:
                known[name] = {'url': lib.upload('admin', name, content, FOLDER)}
            self.used.add(name)
            self.files[code] = known[name]['url']

    def sweep(self):
        for name, row in self.known.items():
            if name not in self.used:
                lib.api('admin', 'DELETE', '/infra/file/delete', params={'id': row['id']})

    # ---------- 数据源、数据集 ----------

    def save(self, kind, path, table, value, at, compare):
        """按编码新建或更新，返回编号。compare 里的列都没变就不动，版本号不会无故增加。"""
        old = lib.one(f'SELECT * FROM `{table}` WHERE deleted = 0 AND code = %s', value['code'])
        self.total[kind] += 1
        if old and all(self.same(old[column], value[key]) for key, column in compare.items()):
            return old['id']
        if old:
            lib.api('admin', 'PUT', path + '/update', {**value, 'id': old['id'], 'version': old['version']})
            return old['id']
        number_ = int(lib.api('admin', 'POST', path + '/create', value))
        lib.backdate(table, number_, at)
        return number_

    @staticmethod
    def same(stored, wanted):
        if stored and isinstance(wanted, str) and wanted.startswith('{'):  # 后端会去掉 JSON 里的空格
            return json.loads(stored) == json.loads(wanted)
        return str(stored if stored is not None else '') == str(wanted if wanted is not None else '')

    @staticmethod
    def http(url, header=None):
        return json.dumps({'apiUrl': url, 'method': 'GET', 'header': json.dumps(header or {}), 'body': ''}, ensure_ascii=False)

    def sources(self):
        when, shop = self.kit.when, lib.API.rsplit('/', 1)[0] + '/app-api/product/spu/page?pageNo=1&pageSize=10'
        jdbc = lambda driver, url, user: json.dumps({'driverName': driver, 'jdbcUrl': url, 'username': user, 'password': ''}, ensure_ascii=False)
        mysql, postgres = 'com.mysql.cj.jdbc.Driver', 'org.postgresql.Driver'
        rows = [
            ('report_files', '报表数据文件', 'http', '各模块定时整理的汇总数据，JSON 文件，存放在文件服务', self.http(self.files['mes_output']), 0, 31),
            ('shop_open_api', '商城公开接口', 'http', '商城前台的商品接口，不需要登录', self.http(shop, {'tenant-id': str(lib.TENANT_ID)}), 0, 16),
            ('erp_replica', '进销存只读库', 'mysql', '进销存从库，只读账号，等网络策略开通后启用',
             jdbc(mysql, 'jdbc:mysql://erp-replica.example.com:3306/erp?useUnicode=true&characterEncoding=UTF-8', 'report_reader'), 1, 14),
            ('hrm_replica', '人事只读库', 'mysql', '考勤和人员信息，含个人信息，启用前需要人事行政部确认',
             jdbc(mysql, 'jdbc:mysql://hrm-replica.example.com:3306/hrm?useUnicode=true&characterEncoding=UTF-8', 'report_reader'), 1, 14),
            ('device_history', '设备时序库', 'postgresql', '设备属性历史，按分钟聚合查询，等账号开通后启用',
             jdbc(postgres, 'jdbc:postgresql://tsdb.example.com:8812/qdb', 'report_reader'), 1, 9),
            ('finance_mart', '财务数据集市', 'postgresql', '费用和预算汇总，每天凌晨更新，筹备中',
             jdbc(postgres, 'jdbc:postgresql://mart.example.com:5432/finance', 'report_reader'), 1, 6),
        ]
        self.closed = []
        for code, name, kind, note, config, status, ago in rows:
            value = {'code': code, 'name': name, 'description': note, 'type': kind, 'config': config, 'status': 0}
            old = lib.one('SELECT id, status FROM report_aj_data_source WHERE deleted = 0 AND code = %s', code)
            if old and status:  # 停用的登记写过一次就不再改
                self.total['source'] += 1
                continue
            number_ = self.save('source', '/report/aj/data-source', 'report_aj_data_source', value, when(-ago, '10:12'), {'config': 'config', 'description': 'description'})
            if status:
                self.closed.append((number_, value, when(-ago, '10:20')))

    def data_sets(self):
        width = self.width['report_aj_data_set', 'sample_result']
        for code, name, note, ago in FILE_SETS:
            transforms = [{'type': 'dict', 'stage': 'after', 'transformScript': json.dumps(LEVELS, ensure_ascii=False)}] if code == 'iot_alert' else []
            self.data_set(code, name, note, self.http(self.files[code]), self.sample(self.facts[code][0], width), ago, transforms=transforms)
        self.data_set('wms_top', '库存数量前八的物料', '在库存明细上合并、排序，取前八', self.http(self.files['wms_stock']), '[{"name":"中性笔","qty":100}]', 26,
                      transforms=[{'type': 'js', 'stage': 'after', 'transformScript': TOP}])
        shop = lib.API.rsplit('/', 1)[0] + '/app-api/product/spu/page?pageNo=1&pageSize=${size}'
        self.data_set('mall_goods', '商城在售商品', '直接读商城前台接口，数量随时变化', self.http(shop, {'tenant-id': str(lib.TENANT_ID)}),
                      '[{"name":"无线鼠标","price":79,"stock":139,"sales":207}]', 15, transforms=[{'type': 'js', 'stage': 'after', 'transformScript': GOODS}],
                      params=[{'name': 'size', 'description': '取多少个商品，最多 100', 'type': 'number', 'sampleValue': '20', 'required': True}], cache=60)
        closed = {row['code'] for row in lib.rows("SELECT code FROM report_aj_data_set WHERE deleted = 0 AND type = 'sql'")}
        for code, name, note, source, query, sample, params in (
                ('erp_order_detail', '销售订单明细', '直连进销存只读库，数据源启用后再启用', 'erp_replica',
                 "SELECT no, order_time, total_count, total_price FROM erp_sale_order WHERE deleted = 0 AND order_time >= '${begin}' ORDER BY order_time DESC",
                 '[{"no":"XSDD20261201000001","order_time":"2026-12-01","total_count":20,"total_price":3600}]',
                 [{'name': 'begin', 'description': '订单开始日期', 'type': 'string', 'sampleValue': f'{self.facts_month():%Y-%m-%d}', 'required': True}]),
                ('hrm_attendance', '月度考勤汇总', '直连人事只读库，数据源启用后再启用', 'hrm_replica',
                 "SELECT dept_name, work_days, late_times, leave_days FROM report_attendance_month WHERE month = '${month}'",
                 '[{"dept_name":"市场部","work_days":21,"late_times":2,"leave_days":1.5}]',
                 [{'name': 'month', 'description': '月份，例如 2026-12', 'type': 'string', 'sampleValue': f'{self.facts_month():%Y-%m}', 'required': True}])):
            if code in closed:
                self.total['set'] += 1
                continue
            self.data_set(code, name, note, query, sample, 13, kind='sql', source=source, params=params, status=1)
        for number_, value, at in self.closed:  # 引用它的数据集建好以后再停用
            version = lib.one('SELECT version FROM report_aj_data_source WHERE id = %s', number_)['version']
            lib.api('admin', 'PUT', '/report/aj/data-source/update', {**value, 'id': number_, 'version': version, 'status': 1})
            lib.backdate('report_aj_data_source', number_, at)

    def facts_month(self):
        return self.kit.BASE.replace(day=1)

    @staticmethod
    def sample(row, limit):
        """结果样例只留一行；列宽不够时从后面去掉几个字段。"""
        row = dict(row)
        while len(json.dumps([row], ensure_ascii=False)) > limit:
            row.popitem()
        return json.dumps([row], ensure_ascii=False)

    def data_set(self, code, name, note, query, sample, ago, kind='http', source=None, transforms=(), params=(), cache=300, status=0):
        number_ = self.save('set', '/report/aj/data-set', 'report_aj_data_set', {
            'code': code, 'name': name, 'description': note, 'type': kind, 'sourceCode': source, 'query': query, 'sampleResult': sample, 'status': status,
            'cacheTime': cache, 'params': list(params), 'transforms': list(transforms)}, self.kit.when(-ago, '14:35'),
            {'query': 'query', 'name': 'name', 'description': 'description'})
        for table in ('report_aj_data_set_param', 'report_aj_data_set_transform'):
            lib.sql(f'UPDATE `{table}` SET create_time = %s, update_time = %s WHERE deleted = 0 AND set_code = %s', self.kit.when(-ago, '14:35'), self.kit.when(-ago, '14:35'), code)
        return number_

    # ---------- 报表 ----------

    def report(self, path, kind, code, name, group, note, full, small, ago, sets=(), author='admin', scope=0, status=0, users=()):
        """报表主表加设计内容：看板、文档的内容用 design 接口保存。"""
        value = {'code': code, 'name': name, 'groupName': group, 'type': kind, 'description': note, 'author': lib.person(author)['name'], 'status': status,
                 'viewScope': scope, 'viewUserIds': [lib.user_id(user) for user in users], 'viewRoleIds': []}
        created = self.kit.when(-ago, '15:20')
        number_ = self.save('report', path, 'report_aj_report', value, created, {'name': 'name', 'description': 'description', 'groupName': 'group_name'})
        content = fit(self.width['report_aj_report', 'content'], full, small)
        old = lib.one('SELECT version, content FROM report_aj_report WHERE id = %s', number_)
        if old['content'] != content:
            body = {'reportId': number_, 'reportCode': code, 'version': old['version'], 'content': content}
            if kind != 'screen':
                body.update(setCodes=[item for item in sets if '#{' + item + '.' in content or f'"{item}"' in content], setParam='{}')
            lib.api('admin', 'PUT', path + '/design', body)
            lib.backdate('report_aj_report', number_, created, self.kit.when(1 - ago, '11:05'))
        return number_

    def boards(self):
        d, facts = self.design, self.facts
        mes, wms, iot, erp = (facts[name][0] for name in ('mes_kpi', 'wms_kpi', 'iot_kpi', 'erp_kpi'))
        path = '/report/aj/dashboard'
        self.report(path, 'screen', 'scr_workshop', '车间生产看板', MADE, '车间入口的大屏，十分钟刷新一次', d.workshop(),
                    d.small_board('车间生产看板', f'报工 {mes["qty"]:,} 件', f'合格率 {mes["rate"]}%', f'在制 {mes["doing"]} 张'), 28)
        self.report(path, 'screen', 'scr_warehouse', '仓储作业看板', FACE, '仓库办公室的大屏', d.warehouse(),
                    d.small_board('仓储作业看板', f'库存 {wms["qty"]:,} 件', f'入库 {wms["in_qty"]:,} 件', f'出库 {wms["out_qty"]:,} 件'), 25)
        self.report(path, 'screen', 'scr_device', '楼宇设备监控大屏', CARE, '值班室使用，显示在线率和最近告警', d.devices(),
                    d.small_board('楼宇设备监控', f'接入 {iot["total"]} 台', f'在线 {iot["online"]} 台', f'待处理 {iot["waiting"]} 条'), 20)
        self.report(path, 'screen', 'scr_sale', '销售经营看板', TRADE, '经营例会使用，只对管理人员开放', d.sales(),
                    d.small_board('销售经营看板', f'订单 {erp["orders"]} 张', f'本月 {erp["month"] / 10000:.1f} 万元', f'今年 {erp["year"] / 10000:.1f} 万元'), 16,
                    scope=1, users=('admin', 'chenyu', 'zhouyining', 'luchuan'))
        self.report(path, 'screen', 'scr_shop', '商城商品看板', TRADE, '数据直接来自商城前台接口', d.shop(),
                    d.small_board('商城商品看板', '销量、库存来自商城接口'), 13)
        self.report(path, 'screen', 'scr_lobby', '前台信息屏', '行政', '前台电视使用，内容固定', d.lobby(),
                    d.small_board('欢迎来访', '请先在前台登记', '领取访客证后进入办公区'), 10)

    def documents(self):
        d, facts, path = self.design, self.facts, '/report/aj/document'
        day, mes, iot = self.facts['wms_kpi'][0]['day'], self.facts['mes_kpi'][0], self.facts['iot_kpi'][0]
        self.report(path, 'excel', 'xls_stock', '库存台账', FACE, '按仓库和规格列出全部库存，可导出 Excel、PDF', d.excel(
            '库存台账', '库存台账', f'编制部门：仓储物流　　数据截止：{day}', 'wms_stock',
            [('物料编码', 'code', 118, 'cell', False), ('物料名称', 'name', 170, 'cell', False), ('规格', 'spec', 150, 'cell', False), ('仓库', 'warehouse', 104, 'middle', False),
             ('单位', 'unit', 56, 'middle', False), ('库存数量', 'qty', 88, 'count', True), ('成本单价', 'price', 88, 'money', False), ('库存金额', 'amount', 110, 'money', True)], 5, True),
            d.small_excel('库存', 'wms_stock', ('物料', 'name'), ('库存', 'qty')), 24, ['wms_stock'])
        self.report(path, 'excel', 'xls_output', '车间生产日报', MADE, '最近 14 个生产日的报工、合格、不良', d.excel(
            '生产日报', '车间生产日报', f'编制部门：硬件试制车间　　数据截止：{day}', 'mes_output',
            [('日期', 'day', 100, 'middle', False), ('报工数', 'qty', 110, 'count', True), ('合格数', 'ok', 110, 'count', True), ('不良数', 'ng', 110, 'count', True),
             ('合格率（%）', 'rate', 110, 'money', False)]),
            d.small_excel('日报', 'mes_output', ('日期', 'day'), ('报工', 'qty')), 23, ['mes_output'])
        self.report(path, 'excel', 'xls_sale', '月度销售汇总表', TRADE, '最近 12 个月已审核订单的张数和金额', d.excel(
            '月度销售', '月度销售汇总表', f'编制部门：销售部　　数据截止：{day}', 'erp_month',
            [('月份', 'month', 110, 'middle', False), ('订单数', 'orders', 100, 'count', True), ('订单额（元）', 'amount', 140, 'money', True), ('平均每单（元）', 'average', 140, 'money', False)]),
            d.small_excel('销售', 'erp_month', ('月份', 'month'), ('金额', 'amount')), 15, ['erp_month'])
        self.report(path, 'word', 'doc_mes_month', '车间生产月报', MADE, '产量、质量和在制工单进度，月底发给各部门', d.month_report(),
                    d.small_word('车间生产月报：本月报工 #{mes_kpi.qty} 件，合格率 #{mes_kpi.rate}%，在制工单 #{mes_kpi.doing} 张。'), 19, ['mes_kpi', 'mes_order'])
        self.report(path, 'word', 'doc_iot_notice', '设备告警处理通知', CARE, '每周发给设备所在部门', d.alert_notice(),
                    d.small_word('设备告警通知：近三十天告警 #{iot_kpi.alerts} 条，待处理 #{iot_kpi.waiting} 条，请及时处理。'), 12, ['iot_kpi', 'iot_alert'])
        self.report(path, 'pdf', 'pdf_certificate', '产品出厂合格证', MADE, 'A5 横向，随产品装箱', d.certificate(),
                    d.small_pdf('合格证'), 11, ['prt_device'])
        self.report(path, 'pdf', 'pdf_stock_check', '库存盘点表', FACE, '账面数已填好，实盘数留空手写', d.stock_check(),
                    d.small_pdf('盘点表'), 8, ['wms_stock', 'wms_kpi'])

    def prints(self):
        d, path = self.design, '/report/aj/print'
        for code, name, note, full, small, data, ago in (
                ('prt_item_label', '物料标签 60 × 40', '贴在料盒上，条码为物料编码，按行批量打印', d.item_label(), d.small_print(60, 40, 'name', '物料'), 'prt_item', 12),
                ('prt_device_label', '设备铭牌 70 × 40', '贴在设备背面，二维码为序列号', d.device_label(), d.small_print(70, 40, 'serial', '序列号', 12), 'prt_device', 11),
                ('prt_sale_out', '销售出库单 A4', '随货同行，一式三份', d.sale_out(), d.small_print(210, 297, 'no', '出库单号', 18), 'prt_sale_out', 11),
                ('prt_check_slip', '出库复核小票 80mm', '热敏打印机使用，贴在外箱上', d.check_slip(), d.small_print(80, 60, 'no', '单号', 12), 'prt_sale_out', 9),
                ('prt_work_card', '随工单 A5', '随产品流转，每道工序签字', d.work_card(), d.small_print(148, 210, 'code', '工单号', 18), 'mes_order', 7)):
            created = self.kit.when(-ago, '16:10')
            content = fit(self.width['report_aj_report', 'content'], full, small)
            old = lib.one('SELECT id, version, content FROM report_aj_report WHERE deleted = 0 AND code = %s', code)
            self.total['report'] += 1
            if not old:
                number_ = int(lib.api('admin', 'POST', path + '/create', {'code': code, 'name': name, 'content': content, 'setCode': data, 'remark': note}))
                lib.backdate('report_aj_report', number_, created)
            elif old['content'] != content:
                lib.api('admin', 'PUT', path + '/design', {'id': old['id'], 'version': old['version'], 'content': content, 'setCode': data})
                lib.backdate('report_aj_report', old['id'], created, self.kit.when(1 - ago, '11:05'))

    # ---------- 分享 ----------

    def shares(self):
        """(报表, 有效天数, 要不要口令, 多少天前创建)。已有同样有效期的就沿用，链接不变。"""
        for code, days, secret, ago in (('scr_lobby', 0, False, 10), ('scr_workshop', 0, False, 25), ('scr_sale', 30, True, 12), ('xls_stock', 7, False, 3),
                                        ('doc_mes_month', 30, False, 18), ('scr_device', 7, True, 16), ('xls_sale', 1, True, 6)):
            self.total['share'] += 1
            if lib.one('SELECT id FROM report_aj_share WHERE deleted = 0 AND report_code = %s AND valid_days = %s', code, days):
                continue
            lib.api('admin', 'POST', '/report/aj/share/create', {'reportCode': code, 'validDays': days, 'passwordEnabled': secret})
            row = lib.one('SELECT id, expire_time FROM report_aj_share WHERE deleted = 0 AND report_code = %s ORDER BY id DESC LIMIT 1', code)
            created = lib.at(lib.day(-ago), '10:40')
            lib.backdate('report_aj_share', row['id'], created)
            if days:
                lib.sql('UPDATE report_aj_share SET expire_time = DATE_ADD(%s, INTERVAL %s DAY) WHERE id = %s', created, days, row['id'])

    # ---------- GoView、UReport ----------

    def projects(self):
        for name, note, status, ago in (('展厅迎宾大屏', '展厅入口横屏，配合讲解使用', 1, 21), ('园区能耗总览', '水、电、空调分项，等电表数据接完再发布', 0, 14), ('年会数据回顾', '全年大事和数字，行政部提供素材', 0, 5)):
            self.total['project'] += 1
            if lib.one('SELECT id FROM report_go_view_project WHERE deleted = 0 AND name = %s', name):
                continue
            number_ = int(lib.api('admin', 'POST', '/report/go-view/project/create', {'name': name}))
            canvas = json.dumps({'editCanvasConfig': {'projectName': name, 'width': 1920, 'height': 1080, 'background': '#0B1A33'}, 'componentList': []}, ensure_ascii=False)
            lib.api('admin', 'PUT', '/report/go-view/project/update', {'id': number_, 'name': name, 'status': status, 'content': canvas, 'remark': note})
            lib.backdate('report_go_view_project', number_, self.kit.when(-ago, '13:45'), self.kit.when(1 - ago, '17:20'))

    def ureports(self):
        d, limit = self.design, self.width['report_ureport_file', 'content']

        def total(rows, *digits):
            return rows + [('合计',) + tuple(round(sum(row[index] for row in rows), digit) for index, digit in enumerate(digits, 1))]

        budget = [('产品设计部', 60000, 41850), ('后端组', 90000, 73620), ('前端组', 60000, 38900), ('测试组', 30000, 16480), ('市场部', 180000, 152300),
                  ('销售部', 120000, 97460), ('客户成功部', 50000, 31240), ('人事行政部', 100000, 88750), ('财务部', 40000, 22310)]
        budget = [row + (row[1] - row[2],) for row in budget]
        cars = [('商务车', 18, 1260, 1480.5), ('轿车', 26, 1935, 1722.0), ('厢式货车', 31, 2870, 3965.8)]
        meals = [('十月', 27, 512, 12800), ('十一月', 27, 540, 13500), ('十二月', 27, 486, 12150)]
        for name, full, small, ago in (
                ('部门费用预算执行表', d.ureport('部门费用预算执行表（第四季度，元）', ('部门', '季度预算', '已使用', '剩余'), total(budget, 0, 0, 0), (110, 100, 100, 100)),
                 d.small_ureport('已用 56 万元'), 17),
                ('公务用车使用统计', d.ureport('公务用车使用统计（本月）', ('车型', '用车次数', '里程（公里）', '油费（元）'), total(cars, 0, 0, 1), (110, 100, 100, 100)),
                 d.small_ureport('用车 75 次'), 12),
                ('员工餐补统计', d.ureport('员工餐补统计（第四季度）', ('月份', '人数', '就餐人次', '餐补金额（元）'), total(meals, 0, 0, 0)[:-1] + [('合计', '', 1538, 38450)], (110, 100, 100, 110)),
                 d.small_ureport('餐补 3.8 万元'), 6)):
            self.total['ureport'] += 1
            content = fit(limit, full, small)
            old = lib.one('SELECT id, content FROM report_ureport_file WHERE deleted = 0 AND name = %s', name)
            if old and old['content'] == content:
                continue
            self.save_ureport(name, content)
            row = lib.one('SELECT id, content FROM report_ureport_file WHERE deleted = 0 AND name = %s', name)
            lib.check(row and row['content'] == content, f'UReport 模板没有保存成功：{name}')
            lib.backdate('report_ureport_file', row['id'], self.kit.when(-ago, '09:50'), self.kit.when(1 - ago, '15:15'))

    @staticmethod
    def save_ureport(name, content):
        """UReport 的模板由它自带的设计器接口保存，地址不在 /admin-api 下面；文件名要编码三次，内容两次。"""
        quote = urllib.parse.quote
        body = urllib.parse.urlencode({'file': quote(quote('db:' + name, safe=''), safe=''), 'content': quote(content, safe='')}).encode()
        request = urllib.request.Request(lib.API.rsplit('/', 1)[0] + '/ureport/designer/saveReportFile', data=body, method='POST', headers={
            'Content-Type': 'application/x-www-form-urlencoded', 'tenant-id': str(lib.TENANT_ID), 'Authorization': 'Bearer ' + lib.token('admin')})
        with urllib.request.urlopen(request, timeout=60) as response:
            answer = response.read().decode('utf-8', 'replace')
        lib.check('"code"' not in answer[:200], f'UReport 设计器接口返回：{answer[:200]}')


def run(ctx, kit):
    Seeder(kit).go()
