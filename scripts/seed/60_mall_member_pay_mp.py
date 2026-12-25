"""商城、会员、支付、公众号：示例科技的办公用品小网店。

做法
  1. 清空商城、会员、支付、公众号的全部表（都由本脚本负责），自增编号从 1 重新开始，所以重跑之后编号不变；
  2. 用真实接口建好店铺配置和商品，再把近 60 天的事情按时间顺序重演一遍：注册、领券、下单、付款、收货、评价、退款、充值、
     签到、砍价、拼团、提现、客服对话。每件事做完，就把它产生的记录改到计划好的时间；
  3. 最后统一单号、补统计表、写公众号数据。
会员和员工账号的口令相同（环境变量 DEMO_PASSWORD），手机号见 data/mall.py，短信验证码从数据库里读。

哪些地方直接写 SQL
  - 没有用优惠券的订单、自提订单、秒杀 / 拼团 / 砍价 / 积分订单：下单接口会因为 trade_order 的非空字段没有默认值而报错。
    价格按后端的规则算出来，普通订单逐笔和结算接口核对；付款以及之后的步骤仍走接口；
  - 发货：接口每次都会去请求微信的订阅消息模板，演示环境没有凭证，不发没有意义的外部请求；
  - 佣金解冻、优惠券和订单过期、拼团到期：本来由定时任务完成，本地没有启用；
  - 推广员、提现申请：同样是非空字段没有赋值；转账单、公众号粉丝和消息：要有真实凭证才能产生；
  - 统计表：本来由定时任务每天写一行。
"""
import collections
import datetime as dt
import heapq
import importlib.util
import itertools
import json
import math
import pathlib
import random
import time
import types
import urllib.error
import urllib.parse
import urllib.request
import zlib

import lib
from lib import api, at, check, insert, later, log, ms, one, rows, sql, user_id

_spec = importlib.util.spec_from_file_location('seed_mall_data', pathlib.Path(__file__).parent / 'data/mall.py')
D = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(D)

HOST = lib.API[:-len('/admin-api')]
APP = HOST + '/app-api'
FOLDER = 'mall'  # 图片在文件库里的目录
ADMIN = 'admin'  # 只有超级管理员有商城、会员、支付、公众号的菜单
SECOND, MINUTE, DAY = dt.timedelta(seconds=1), dt.timedelta(minutes=1), dt.timedelta(days=1)
NORMAL, SECKILL, BARGAIN, COMBINATION, POINT = range(5)  # 订单类型
EXPRESS, PICK_UP = 1, 2  # 配送方式

shop = types.SimpleNamespace()  # 本次执行的状态，在 run() 里填
MEMBERS = {}  # 手机尾号 -> 会员
GOODS = {}  # 商品键 -> {spu_id, skus, ...}
SKUS = {}  # SKU 编号 -> SKU
IDS = collections.defaultdict(dict)  # 各种名称 -> 编号


# ========== 时间 ==========

def when(day, clock):
    """第几天的某个时刻（补上固定的秒数）。今天的安排压缩到已经过去的时间里，保证不出现未来的记录。"""
    moment = at(shop.today + day * DAY, clock)
    if day < 0:
        return moment.replace(second=zlib.crc32(f'{day} {clock}'.encode()) % 60)
    opens, closes = at(shop.today, '07:30'), at(shop.today, '22:30')
    share = min(max((moment - opens) / (closes - opens), 0), 1)
    return (opens + share * (shop.now - opens)).replace(microsecond=0)


def handled(moment, minutes):
    """经办人处理的时间：往后推若干工作分钟；还没到的话，取现在之前的某个时刻，保证这一步已经发生。"""
    done = later(moment, minutes)
    return done if done <= shop.now else moment + (shop.now - moment) / 3


def some_time(rng, first, last):
    """first 点到 last 点之间随便一个时刻。"""
    return f'{rng.randint(first, last):02d}:{rng.randint(0, 59):02d}:{rng.randint(0, 59):02d}'


def plan(moment, action, *args):
    """安排一件事；计划时间晚于现在的不会发生。"""
    if moment <= shop.now:
        heapq.heappush(shop.queue, (moment, next(shop.order), action, args))


def replay():
    """按时间顺序把安排好的事情做一遍，每做完一件就改时间。"""
    done = 0
    while shop.queue:
        moment, _, action, args = heapq.heappop(shop.queue)
        action(moment, *args)
        stamp(moment)
        done += 1
        if done % 250 == 0:
            log(f'  重演到 {moment:%m-%d}，已完成 {done} 步')
    return done


# 接口写入时取当前时间的字段；其余时间字段（活动起止、有效期）是计划值，不能动
MOMENTS = {
    'member_user': ['login_date'],
    'product_comment': ['reply_time'],
    'promotion_coupon': ['use_time'],
    'promotion_combination_record': ['start_time', 'end_time'],
    'promotion_bargain_record': ['end_time'],
    'promotion_diy_template': ['used_time'],
    'promotion_kefu_conversation': ['last_message_time'],
    'trade_order': ['pay_time', 'finish_time', 'cancel_time', 'delivery_time', 'receive_time'],
    'trade_after_sale': ['audit_time', 'refund_time', 'delivery_time', 'receive_time'],
    'trade_brokerage_user': ['bind_user_time', 'brokerage_time'],
    'trade_brokerage_withdraw': ['audit_time', 'transfer_time'],
    'pay_order': ['success_time', 'notify_time'],
    'pay_refund': ['success_time'],
    'pay_notify_task': ['next_notify_time', 'last_execute_time'],
    'pay_wallet_recharge': ['pay_time', 'refund_time'],
    'pay_demo_order': ['pay_time', 'refund_time'],
}
DERIVED = {  # 由创建时间推算的字段，要赶在创建时间改掉之前算
    'promotion_coupon': "valid_start_time = IF(valid_start_time BETWEEN '{b}' AND NOW() + INTERVAL 1 MINUTE, '{t}', valid_start_time)",
    'trade_brokerage_record': "unfreeze_time = IF(create_time >= '{b}' AND frozen_days > 0, '{t}' + INTERVAL frozen_days DAY, unfreeze_time)",
}


def prepare_stamp(tables):
    begin = f'{shop.begin:%Y-%m-%d %H:%M:%S}'
    parts = [  # 下单接口漏填、数据库又没有合理默认值的字段
        'UPDATE pay_order SET success_time = NULL, notify_time = NULL WHERE status = 0 AND success_time IS NOT NULL',
        'UPDATE trade_order SET comment_status = 0 WHERE comment_status IS NULL',
        'UPDATE trade_order SET refund_point = 0 WHERE refund_point IS NULL',
        'UPDATE trade_order SET brokerage_user_id = NULL WHERE brokerage_user_id = 0',
        'UPDATE trade_order_item SET comment_status = COALESCE(comment_status, 0), adjust_price = COALESCE(adjust_price, 0) WHERE comment_status IS NULL OR adjust_price IS NULL',
        'UPDATE product_comment SET visible = 1, reply_status = COALESCE(reply_status, 0) WHERE visible IS NULL',
        'UPDATE member_user SET experience = 0 WHERE experience IS NULL',
    ]
    for table in tables:
        changes = [DERIVED[table].replace('{b}', begin).replace('{t}', '@T@')] if table in DERIVED else []
        changes += [f"`{name}` = IF(`{name}` >= '{begin}', '@T@', `{name}`)" for name in ['create_time'] + MOMENTS.get(table, [])]
        parts.append(f"UPDATE `{table}` SET {', '.join(changes)}, update_time = '@T@' WHERE update_time >= '{begin}'")
    shop.stamp = ';\n'.join(parts)


def stamp(moment):
    """把脚本开始之后写入的记录改到 moment。改过的都早于脚本开始时间，不会被第二次选中。"""
    sql(shop.stamp.replace('@T@', f'{min(moment, shop.now):%Y-%m-%d %H:%M:%S}'))


# ========== 会员端接口 ==========

def send(method, path, data=None, token=None, terminal=20, ip='203.0.113.1'):
    """调用会员端接口，返回 {code, data, msg}。"""
    url, body = APP + path, None
    if method in ('GET', 'DELETE') and data:
        url += '?' + urllib.parse.urlencode(data)
    elif data is not None:
        body = json.dumps(data, ensure_ascii=False).encode()
    headers = {'Content-Type': 'application/json', 'tenant-id': str(lib.TENANT_ID), 'User-Agent': lib.AGENT,
               'terminal': str(terminal), 'X-Forwarded-For': ip}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    request = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as error:
        return {'code': error.code, 'msg': error.read().decode('utf-8', 'replace')[:200]}


def app(tail, method, path, data=None):
    """以某个会员（手机尾号）的身份调用会员端接口，返回 data。"""
    member = MEMBERS[tail]
    reply = send(method, path, data, member['token'], member['terminal'], member['ip'])
    if reply.get('code') != 0:
        raise lib.ApiError(f'会员 {tail}', method, path, reply.get('code'), reply.get('msg'))
    return reply.get('data')


def wait_notified(kind, data_id):
    """等支付（1）或退款（2）的结果通知到业务单据。"""
    for _ in range(500):
        task = one('SELECT id, status FROM pay_notify_task WHERE type = %s AND data_id = %s ORDER BY id DESC LIMIT 1', kind, data_id)
        if task and task['status']:
            reply = task['status'] != 10 and one('SELECT response FROM pay_notify_log WHERE task_id = %s ORDER BY id DESC LIMIT 1', task['id'])
            check(task['status'] == 10, f'支付通知失败（类型 {kind}，单据 {data_id}）：{reply}')
            return
        time.sleep(0.01)
    raise RuntimeError(f'等不到支付通知（类型 {kind}，单据 {data_id}）')


# ========== 清理与图片 ==========

def clean(tables):
    sql(';\n'.join(f'DELETE FROM `{table}` WHERE tenant_id = {lib.TENANT_ID};\nALTER TABLE `{table}` AUTO_INCREMENT = 1' for table in tables))
    sql("DELETE FROM system_sms_code WHERE mobile LIKE '19900006%'")
    for table in ('system_oauth2_access_token', 'system_oauth2_refresh_token'):  # 会员都删了，上次中断留下的登录凭证也不要留
        sql(f'DELETE FROM {table} WHERE user_type = 1 AND tenant_id = {lib.TENANT_ID}')
    log(f'清空 {len(tables)} 张表')


def pictures():
    """上传脚本画的小图；内容没变的沿用上次的地址，用不到的旧图删掉。"""
    wanted = {key: D.product_picture(key) for key in D.PICTURES}
    wanted.update({f'brand-{i}': D.mark(name[0], color) for i, (name, color, *_) in enumerate(D.BRANDS)})
    wanted.update({f'express-{code}': D.mark(name[0], color) for code, name, color, *_ in D.EXPRESSES})
    wanted.update({f'avatar-{i}': D.avatar(*colors) for i, colors in enumerate(D.AVATARS)})
    wanted.update({f'level-{level}': D.badge(color, level) for _, level, _, _, color in D.LEVELS})
    wanted.update({f'level-card-{level}': D.level_card(color, name) for name, level, _, _, color in D.LEVELS})
    wanted.update({f'banner-{key}': D.banner(*parts) for key, parts in D.BANNERS.items()})
    wanted['store'] = D.mark('店', '#3d5a80')
    wanted['payee'] = D.payee()
    names = {key: f'{key}-{zlib.crc32(content.encode()):08x}.svg' for key, content in wanted.items()}
    known = {row['name']: row for row in rows('SELECT id, name, url FROM infra_file WHERE deleted = 0 AND path LIKE %s', FOLDER + '/%')}
    fresh = [key for key, name in names.items() if name not in known]
    shop.pic = {key: known[name]['url'] if name in known else lib.upload(ADMIN, name, wanted[key], FOLDER) for key, name in names.items()}
    stale = [row['id'] for name, row in known.items() if name not in names.values()]
    for file_id in stale:
        api(ADMIN, 'DELETE', '/infra/file/delete', {'id': file_id})
    log(f'图片 {len(wanted)} 张，新上传 {len(fresh)} 张')


# ========== 店铺配置 ==========

def setup_shop():
    """交易、配送、支付、会员的基础配置。"""
    pic = shop.pic
    api(ADMIN, 'PUT', '/trade/config/save', {
        'afterSaleRefundReasons': D.REFUND_REASONS, 'afterSaleReturnReasons': D.RETURN_REASONS,
        'deliveryExpressFreeEnabled': True, 'deliveryExpressFreePrice': shop.free_from, 'deliveryPickUpEnabled': True,
        'brokerageEnabled': True, 'brokerageEnabledCondition': 2, 'brokerageBindMode': 1, 'brokeragePosterUrls': [pic['banner-office'], pic['banner-paper']],
        'brokerageFirstPercent': 10, 'brokerageSecondPercent': 3, 'brokerageWithdrawMinPrice': 1000, 'brokerageWithdrawFeePercent': 1,
        'brokerageFrozenDays': 7, 'brokerageWithdrawTypes': [2, 3, 4]})

    refund = HOST + '/admin-api/pay/demo-order/update-refunded'
    transfer = HOST + '/admin-api/pay/demo-withdraw/update-transferred'
    for key, name, remark, order_url, refund_url, transfer_url in (
            ('mall', '办公用品商城', '网店订单收款与退款', APP + '/trade/order/update-paid', HOST + '/admin-api/trade/after-sale/update-refunded',
             HOST + '/admin-api/trade/brokerage-withdraw/update-transferred'),
            ('wallet', '会员钱包', '余额充值与充值退款', HOST + '/admin-api/pay/wallet-recharge/update-paid', HOST + '/admin-api/pay/wallet-recharge/update-refunded', transfer),
            ('demo', '支付演示', '给新同事演示支付、退款和转账流程', HOST + '/admin-api/pay/demo-order/update-paid', refund, transfer),
            ('cashier', '门店收银', '自提点补差价，收银系统尚未对接', APP + '/cashier/pay-notify', APP + '/cashier/refund-notify', transfer)):
        IDS['app'][key] = app_id = api(ADMIN, 'POST', '/pay/app/create', {
            'appKey': key, 'name': name, 'status': 0, 'remark': remark, 'orderNotifyUrl': order_url, 'refundNotifyUrl': refund_url, 'transferNotifyUrl': transfer_url})
        IDS['channel'][key] = api(ADMIN, 'POST', '/pay/channel/create', {
            'appId': app_id, 'code': 'mock', 'status': 0, 'feeRate': 0, 'remark': '模拟支付，不会产生真实扣款', 'config': '{"name":"mock"}'})

    for sort, (code, name, _, prefix, on) in enumerate(D.EXPRESSES, 1):
        IDS['express'][name] = api(ADMIN, 'POST', '/trade/delivery/express/create',
                                   {'code': code, 'name': name, 'logo': pic[f'express-{code}'], 'sort': sort, 'status': 0 if on else 1})
    near, remote = districts()
    for sort, (name, mode, normal, far, free) in enumerate(D.TEMPLATES, 1):
        charges = [dict(zip(('areaIds', 'startCount', 'startPrice', 'extraCount', 'extraPrice'), (areas, *price))) for areas, price in ((near, normal), (remote, far))]
        IDS['template'][name] = api(ADMIN, 'POST', '/trade/delivery/express-template/create', {
            'name': name, 'chargeMode': mode, 'sort': sort, 'charges': charges,
            'frees': [{'areaIds': near, 'freeCount': free[0], 'freePrice': free[1]}] if free else []})
    shop.remote = set(remote)
    for name, intro, phone, area, address, opens, closes, lat, lng, verifiers, on in D.STORES:
        IDS['store'][name] = store = api(ADMIN, 'POST', '/trade/delivery/pick-up-store/create', {
            'name': name, 'introduction': intro, 'phone': phone, 'areaId': area, 'detailAddress': address, 'logo': pic['store'],
            'openingTime': opens, 'closingTime': closes, 'latitude': lat, 'longitude': lng, 'status': 0 if on else 1})
        api(ADMIN, 'POST', '/trade/delivery/pick-up-store/bind', {'id': store, 'verifyUserIds': [user_id(name) for name in verifiers.split()]})

    api(ADMIN, 'PUT', '/member/config/save', {'pointTradeDeductEnable': True, 'pointTradeDeductUnitPrice': 1, 'pointTradeDeductMaxPrice': 2000, 'pointTradeGivePoint': 1})
    for name, level, experience, percent, _ in D.LEVELS:
        IDS['level'][name] = api(ADMIN, 'POST', '/member/level/create', {
            'name': name, 'level': level, 'experience': experience, 'discountPercent': percent, 'icon': pic[f'level-{level}'], 'backgroundUrl': pic[f'level-card-{level}'], 'status': 0})
    for name, remark, on in D.GROUPS:
        IDS['group'][name] = api(ADMIN, 'POST', '/member/group/create', {'name': name, 'remark': remark, 'status': 0 if on else 1})
    for name in D.TAGS:
        IDS['tag'][name] = api(ADMIN, 'POST', '/member/tag/create', {'name': name})
    for day, point, experience in D.SIGN_IN:
        api(ADMIN, 'POST', '/member/sign-in/config/create', {'day': day, 'point': point, 'experience': experience, 'status': 0})
    for name, price, bonus, on in D.RECHARGE_PACKAGES:
        IDS['package'][name] = api(ADMIN, 'POST', '/pay/wallet-recharge-package/create', {'name': name, 'payPrice': price, 'bonusPrice': bonus, 'status': 0 if on else 1})
    log(f'店铺配置：支付应用 {len(IDS["app"])}，快递 {len(D.EXPRESSES)}，运费模板 {len(D.TEMPLATES)}，自提点 {len(D.STORES)}，会员等级 {len(D.LEVELS)}')


def districts():
    """全部可配送的区县编号，分成普通和偏远两组。后端只认区县编号，不认“全国”或省份。"""
    near, remote = [], []

    def leaves(node):
        children = node.get('children') or []
        return [node['id']] if not children else [leaf for child in children for leaf in leaves(child)]

    tree = api(ADMIN, 'GET', '/system/area/tree')
    if len(tree) == 1:
        tree = tree[0].get('children') or []
    for province in tree:
        if province['name'] not in D.UNSERVED:
            (remote if province['name'] in D.REMOTE else near).extend(leaves(province))
    check(near and remote, '地区树里没有找到可配送的区县')
    return near, remote


def setup_goods():
    """分类、品牌、规格和 24 个商品。"""
    pic = shop.pic
    for sort, (name, key, children) in enumerate(D.CATEGORIES, 1):
        parent = api(ADMIN, 'POST', '/product/category/create', {'parentId': 0, 'name': name, 'picUrl': pic[key], 'sort': sort, 'status': 0})
        for order, (child, child_key) in enumerate(children, 1):
            IDS['category'][child] = api(ADMIN, 'POST', '/product/category/create', {'parentId': parent, 'name': child, 'picUrl': pic[child_key], 'sort': order, 'status': 0})
    for sort, (name, _, intro, on) in enumerate(D.BRANDS):
        IDS['brand'][name] = api(ADMIN, 'POST', '/product/brand/create', {'name': name, 'picUrl': pic[f'brand-{sort}'], 'sort': sort + 1, 'description': intro, 'status': 0 if on else 1})
    values = {}
    for name, remark, choices in D.PROPERTIES:
        prop = api(ADMIN, 'POST', '/product/property/create', {'name': name, 'remark': remark})
        for choice in choices.split():
            values[name, choice] = prop, api(ADMIN, 'POST', '/product/property/value/create', {'propertyId': prop, 'name': choice, 'remark': ''})
    for index, spu in enumerate(D.SPUS, 1):
        combos = list(itertools.product(*[[(name, value) for value in choices.split()] for name, choices in spu['specs']]))
        skus = []
        for number, combo in enumerate(combos, 1):
            extra = sum(spu['extra'].get(value, 0) for _, value in combo)
            skus.append({
                'name': spu['name'], 'price': spu['price'] + extra, 'marketPrice': spu['market'] + extra, 'costPrice': spu['cost'] + extra * 6 // 10,
                'barCode': f'SL{index:03d}{number:02d}', 'picUrl': pic[spu['key']], 'stock': spu['stock'] - 10 * (number - 1), 'weight': spu['weight'], 'volume': spu['volume'],
                'firstBrokeragePrice': 0, 'secondBrokeragePrice': 0,
                'properties': [{'propertyId': values[pair][0], 'propertyName': pair[0], 'valueId': values[pair][1], 'valueName': pair[1]} for pair in combo]})
        spu_id = api(ADMIN, 'POST', '/product/spu/create', {
            'name': spu['name'], 'keyword': f"{spu['category']},{spu['brand']}", 'introduction': spu['intro'],
            'description': ''.join(f'<p>{line}。</p>' for line in spu['details']) + f'<p><img src="{pic[spu["key"]]}" alt="{spu["name"]}"/></p>',
            'categoryId': IDS['category'][spu['category']], 'brandId': IDS['brand'][spu['brand']], 'picUrl': pic[spu['key']], 'sliderPicUrls': [pic[spu['key']]],
            'sort': 100 - index, 'specType': bool(spu['specs']), 'deliveryTypes': list(spu.get('delivery', (EXPRESS, PICK_UP))),
            'deliveryTemplateId': IDS['template'][spu['template']], 'giveIntegral': spu['points'], 'subCommissionType': False,
            'virtualSalesCount': spu['virtual'], 'salesCount': 0, 'browseCount': 0, 'skus': skus})
        GOODS[spu['key']] = {**spu, 'spu_id': spu_id, 'skus': []}
        if spu.get('status'):
            api(ADMIN, 'PUT', '/product/spu/update-status', {'id': spu_id, 'status': 0 if spu['status'] == 'warehouse' else -1})
    keys = {goods['spu_id']: key for key, goods in GOODS.items()}
    for row in rows('''SELECT k.id, k.spu_id, k.properties, k.price, k.pic_url, k.weight, k.volume, s.name, s.category_id, s.give_integral, s.delivery_template_id
                       FROM product_sku k JOIN product_spu s ON s.id = k.spu_id WHERE k.deleted = 0 ORDER BY k.id'''):
        row.update(key=keys[row['spu_id']], weight=float(row['weight']), volume=float(row['volume']), properties=json.loads(row['properties'] or '[]'))
        row['values'] = [item['valueName'] for item in row['properties']]
        SKUS[row['id']] = row
        GOODS[row['key']]['skus'].append(row)
    log(f'商品：分类 {sum(1 + len(c[2]) for c in D.CATEGORIES)}，品牌 {len(D.BRANDS)}，SPU {len(GOODS)}，SKU {len(SKUS)}')


def sku_of(key, value=None):
    """某个商品的 SKU；给了规格值就取那一个，否则取第一个。"""
    return next(sku for sku in GOODS[key]['skus'] if value is None or value in sku['values'])


# ========== 活动 ==========
# 活动在重演到开始那天才创建，历史订单就只会享受当时有效的活动。已经结束的活动，创建时结束时间先放到明天（接口要求是将来），重演到结束那天再改回去。

CHILDREN = {'promotion_discount_activity': 'promotion_discount_product', 'promotion_seckill_activity': 'promotion_seckill_product',
            'promotion_combination_activity': 'promotion_combination_product'}


def period(start, end):
    begins, ends = at(shop.today + start * DAY, '00:00'), at(shop.today + end * DAY, '23:59')
    return ms(begins), ms(ends if ends > dt.datetime.now() + dt.timedelta(hours=3) else dt.datetime.now() + DAY)


def plan_activity(table, start, end, off, create, *args):
    """安排活动的创建、到期和提前关闭。create(...) 返回活动编号。"""
    def opening(moment):
        activity = create(*args)
        shop.ends.append((table, activity, end))
        if start <= 0:
            stamp(moment - dt.timedelta(hours=7))  # 前一天下午建好，零点开始

        def ending(_):
            end_activity(table, activity, end)

        def closing(_):
            api(ADMIN, 'PUT', '/promotion/' + table[len('promotion_'):].replace('_', '-') + '/close', params={'id': activity})

        if end < 0:
            plan(at(shop.today + end * DAY, '23:59'), ending)
        if off:
            stop = min(end, start + 8 if end > 0 else end, -1)
            plan(at(shop.today + stop * DAY, '17:45'), closing)
    plan(at(shop.today + start * DAY, '00:00') if start <= 0 else when(-2, '16:30'), opening)


def end_activity(table, activity, end):
    """把活动的结束时间写成计划的那天。"""
    close = f"end_time = '{at(shop.today + end * DAY, '23:59'):%Y-%m-%d %H:%M:%S}'"
    statements = [f'UPDATE {table} SET {close}, update_time = update_time WHERE id = {activity}']
    if table in CHILDREN:
        statements.append(f'UPDATE {CHILDREN[table]} SET activity_{close}, update_time = update_time WHERE activity_id = {activity}')
    sql(';'.join(statements))


def setup_promotions():
    """优惠券、满减、折扣、秒杀、拼团、砍价、积分兑换：只登记，重演时才创建。"""
    pic = shop.pic

    def coupon(moment, item):
        body = {'name': item['name'], 'description': item['note'], 'totalCount': item['total'], 'takeLimitCount': item['each'], 'takeType': item['take'], 'usePrice': item['use'],
                'productScope': item['scope'], 'productScopeValues': [GOODS[v]['spu_id'] if item['scope'] == D.SPU else IDS['category'][v] for v in item['values']],
                'discountType': item['kind'], 'discountPrice': item['amount'] if item['kind'] == D.MINUS else None,
                'discountPercent': item['amount'] if item['kind'] == D.PERCENT else None, 'discountLimitPrice': item['cap']}
        if item['dates']:
            start, end = period(*item['dates'])
            body.update(validityType=1, validStartTime=f'{dt.datetime.fromtimestamp(start / 1000):%Y-%m-%d %H:%M:%S}',
                        validEndTime=f'{dt.datetime.fromtimestamp(end / 1000):%Y-%m-%d %H:%M:%S}')
        else:
            body.update(validityType=2, fixedStartTerm=0, fixedEndTerm=item['term'])
        IDS['coupon'][item['key']] = template = api(ADMIN, 'POST', '/promotion/coupon-template/create', body)
        if item['off']:
            plan(at(shop.today + item['dates'][1] * DAY, '18:00'),
                 lambda _: api(ADMIN, 'PUT', '/promotion/coupon-template/update-status', {'id': template, 'status': 1}))

    def reward(name, start, end, condition, scope, values, rules, remark, off):
        start, end = period(start, end)
        IDS['reward'][name] = found = api(ADMIN, 'POST', '/promotion/reward-activity/create', {
            'name': name, 'startTime': start, 'endTime': end, 'remark': remark, 'conditionType': condition, 'productScope': scope,
            'productScopeValues': [IDS['category'][value] for value in values],
            'rules': [{'limit': rule['limit'], 'discountPrice': rule['discountPrice'], 'freeDelivery': rule.get('freeDelivery', False), 'point': rule.get('point', 0),
                       'giveCouponTemplateCounts': {IDS['coupon'][rule['gift']]: 1} if rule.get('gift') else {}} for rule in rules]})
        return found

    def discount(name, start, end, products, remark, off):
        start, end = period(start, end)
        return api(ADMIN, 'POST', '/promotion/discount-activity/create', {'name': name, 'startTime': start, 'endTime': end, 'remark': remark, 'products': [
            {'spuId': sku['spu_id'], 'skuId': sku['id'], 'discountType': kind, 'discountPercent': value * 100 if kind == D.PERCENT else None,
             'discountPrice': value if kind == D.MINUS else None} for key, kind, value in products for sku in GOODS[key]['skus']]})

    def seckill(name, key, start, end, percent, stock, slots, remark, off):
        IDS['seckill'][key] = found = api(ADMIN, 'POST', '/promotion/seckill-activity/create', {
            'spuId': GOODS[key]['spu_id'], 'name': name, 'remark': remark, **dict(zip(('startTime', 'endTime'), period(start, end))), 'sort': 10,
            'configIds': [IDS['slot'][slot] for slot in slots], 'totalLimitCount': 2, 'singleLimitCount': 1,
            'products': [{'skuId': sku['id'], 'seckillPrice': sku['price'] * percent // 1000 * 10, 'stock': stock} for sku in GOODS[key]['skus']]})
        return found

    def combination(code, name, key, size, percent, start, end, hours, virtual, off):
        IDS['combination'][code] = found = api(ADMIN, 'POST', '/promotion/combination-activity/create', {
            'name': name, 'spuId': GOODS[key]['spu_id'], 'totalLimitCount': 5, 'singleLimitCount': 3, **dict(zip(('startTime', 'endTime'), period(start, end))),
            'userSize': size, 'virtualGroup': virtual, 'limitDuration': hours,
            'products': [{'spuId': sku['spu_id'], 'skuId': sku['id'], 'combinationPrice': sku['price'] * percent // 1000 * 10} for sku in GOODS[key]['skus']]})
        return found

    def bargain(code, name, key, value, first, floor, most, helpers, stock, start, end, off):
        IDS['bargain'][code] = found = api(ADMIN, 'POST', '/promotion/bargain-activity/create', {
            'name': name, 'spuId': GOODS[key]['spu_id'], 'skuId': sku_of(key, value)['id'], 'bargainFirstPrice': first, 'bargainMinPrice': floor, 'stock': stock,
            'totalLimitCount': 2, **dict(zip(('startTime', 'endTime'), period(start, end))), 'helpMaxCount': helpers, 'bargainCount': 5, 'randomMinPrice': floor, 'randomMaxPrice': most})
        return found

    def points(moment, key, value, point, price, stock, limit, remark, off):
        IDS['point'][key] = found = api(ADMIN, 'POST', '/promotion/point-activity/create', {'spuId': GOODS[key]['spu_id'], 'remark': remark, 'sort': 10, 'products': [
            {'skuId': sku_of(key, value)['id'], 'count': limit, 'point': point, 'price': price, 'stock': stock}]})
        if off:
            plan(when(-6, '17:30'), lambda _: api(ADMIN, 'PUT', '/promotion/point-activity/close', params={'id': found}))

    for item in D.COUPONS:
        plan(when(item['day'], '09:40'), coupon, item)
    for item in D.REWARDS:
        plan_activity('promotion_reward_activity', item[1], item[2], item[-1], reward, *item)
    for item in D.DISCOUNTS:
        plan_activity('promotion_discount_activity', item[1], item[2], item[-1], discount, *item)
    for name, start, end, on in D.SECKILL_SLOTS:
        IDS['slot'][name] = api(ADMIN, 'POST', '/promotion/seckill-config/create', {'name': name, 'startTime': start, 'endTime': end, 'sliderPicUrls': [pic['banner-seckill']], 'status': 0 if on else 1})
    for item in D.SECKILLS:
        plan_activity('promotion_seckill_activity', item[2], item[3], item[-1], seckill, *item)
    for item in D.COMBINATIONS:
        plan_activity('promotion_combination_activity', item[5], item[6], item[-1], combination, *item)
    for item in D.BARGAINS:
        plan_activity('promotion_bargain_activity', item[9], item[10], item[-1], bargain, *item)
    for number, item in enumerate(D.POINT_GOODS):
        plan(when(-33 + number, '11:10'), points, *item)


def setup_content():
    """文章、轮播图和页面装修。"""
    pic = shop.pic
    categories = [{'name': name, 'picUrl': pic[key], 'status': 0, 'sort': sort} for sort, (name, key, _) in enumerate(D.ARTICLE_CATEGORIES, 1)]
    for category in categories:
        IDS['article'][category['name']] = category['id'] = api(ADMIN, 'POST', '/promotion/article-category/create', category)
    created = []
    for sort, (category, title, author, key, intro, lines, day, hot, front, on) in enumerate(D.ARTICLES, 1):
        article = api(ADMIN, 'POST', '/promotion/article/create', {
            'categoryId': IDS['article'][category], 'spuId': GOODS[key]['spu_id'], 'title': title, 'author': author, 'picUrl': pic[key], 'introduction': intro, 'sort': sort,
            'status': 0 if on else 1, 'recommendHot': hot, 'recommendBanner': front, 'content': ''.join(f'<p>{line}</p>' for line in lines)})
        created.append((article, when(day, '14:20'), min(900, 12 * -day + 40 * hot + 25 * front)))
    for category, (_, _, on) in zip(categories, D.ARTICLE_CATEGORIES):
        if not on:  # 停用的分类下不能新建文章，所以最后才停用
            api(ADMIN, 'PUT', '/promotion/article-category/update', {**category, 'status': 1})
    for sort, (title, key, position, url, memo, on) in enumerate(D.BANNER_LIST, 1):
        api(ADMIN, 'POST', '/promotion/banner/create', {'title': title, 'url': url, 'picUrl': pic[f'banner-{key}'], 'position': position, 'sort': sort, 'status': 0 if on else 1, 'memo': memo})

    def decorate(kind, target, value):
        value = json.dumps(value, ensure_ascii=False, separators=(',', ':'))
        check(len(value) <= 255, f'装修内容超过 255 个字符：{value}')
        api(ADMIN, 'PUT', f'/promotion/{kind}/update-property', {'id': target, 'property': value})

    def layout(key, title):
        article = one('SELECT id FROM promotion_article WHERE title = %s', title)['id']
        return {'components': [{'id': 'ImageBar', 'property': {'imgUrl': pic[f'banner-{key}'], 'style': {}}}, {'id': 'PromotionArticle', 'property': {'id': article, 'style': {}}}]}

    for name, remark, key, home, mine, used in D.DIY_TEMPLATES:
        template = api(ADMIN, 'POST', '/promotion/diy-template/create', {'name': name, 'remark': remark, 'previewPicUrls': [pic[f'banner-{key}']]})
        decorate('diy-template', template, D.DIY_TAB_BAR)
        for page in rows('SELECT id, name FROM promotion_diy_page WHERE template_id = %s', template):
            decorate('diy-page', page['id'], layout(key, home if page['name'] == '首页' else mine))
        if used:
            api(ADMIN, 'PUT', '/promotion/diy-template/use', params={'id': template})
    for name, remark, key, title in D.DIY_PAGES:
        page = api(ADMIN, 'POST', '/promotion/diy-page/create', {'name': name, 'remark': remark, 'previewPicUrls': [pic[f'banner-{key}']]})
        decorate('diy-page', page, layout(key, title))
    stamp(when(-60, '15:10'))
    sql(';'.join(f"UPDATE promotion_article SET create_time = '{moment}', update_time = '{moment}', browse_count = {seen} WHERE id = {article}" for article, moment, seen in created))
    sql('UPDATE promotion_banner SET browse_count = 320 + 97 * (9 - id), update_time = create_time WHERE status = 0')


# ========== 会员 ==========

def register(moment, member):
    """短信验证码注册，后台补全资料，填收货地址。"""
    tail = member['tail']
    way = {'terminal': member['terminal'], 'ip': member['ip']}
    for path, body in (('/member/auth/send-sms-code', lambda: {'mobile': member['mobile'], 'scene': 5}),
                       ('/member/auth/register', lambda: {
                           'mobile': member['mobile'], 'nickname': member['nickname'], 'password': lib.PASSWORD,
                           'code': str(one('SELECT code FROM system_sms_code WHERE mobile = %s ORDER BY id DESC LIMIT 1', member['mobile'])['code'])})):
        reply = send('POST', path, body(), **way)
        check(reply.get('code') == 0, f'会员 {tail} 注册失败：{path} {reply.get("code")} {reply.get("msg")}')
    member.update(id=reply['data']['userId'], token=reply['data']['accessToken'])
    MEMBERS[tail] = member
    api(ADMIN, 'PUT', '/member/user/update', {
        'id': member['id'], 'mobile': member['mobile'], 'status': 0, 'nickname': member['nickname'], 'name': member['name'], 'sex': member['sex'], 'areaId': member['area'],
        'birthday': ms(dt.date.fromisoformat(member['birthday'])), 'avatar': shop.pic[f'avatar-{member["id"] % len(D.AVATARS)}'], 'mark': member['note'],
        'email': f'member{tail}@example.com', 'introduction': D.INTRODUCTIONS.get(tail, ''), 'tagIds': [IDS['tag'][tag] for tag in member['tags']],
        'groupId': IDS['group'][member['group']]})
    add_address(moment, tail, member['name'], member['area'], member['address'], True)
    boss = D.BINDINGS.get(tail)
    if boss:
        insert('trade_brokerage_user', {'id': member['id'], 'bind_user_id': MEMBERS[boss]['id'], 'bind_user_time': moment, 'brokerage_enabled': 0,
                                        'price': 0, 'frozen_price': 0, 'brokerage_price': 0, 'create_time': moment}, by=member['id'])
    # 新人券是异步发放的
    for _ in range(200):
        if one('SELECT COUNT(*) AS n FROM promotion_coupon WHERE user_id = %s', member['id'])['n'] >= 2:
            break
        time.sleep(0.01)


def add_address(moment, tail, name, area, address, default):
    found = app(tail, 'POST', '/member/address/create', {'name': name, 'mobile': MEMBERS[tail]['mobile'], 'areaId': area, 'detailAddress': address, 'defaultStatus': default})
    MEMBERS[tail].setdefault('addresses', []).append({'id': found, 'name': name, 'area': area, 'detail': address})


def promote(moment, tail):
    """成为推广员。"""
    member = MEMBERS[tail]['id']
    if one('SELECT id FROM trade_brokerage_user WHERE id = %s', member):
        sql('UPDATE trade_brokerage_user SET brokerage_enabled = 1, brokerage_time = %s, update_time = %s WHERE id = %s', f'{moment}', moment, member)
    else:  # 没有上级时 bind_user_id 存 0：字段不允许为空
        insert('trade_brokerage_user', {'id': member, 'bind_user_id': 0, 'brokerage_enabled': 1, 'brokerage_time': f'{moment}',
                                        'price': 0, 'frozen_price': 0, 'brokerage_price': 0, 'create_time': moment}, by=member)


def sign_in(moment, tail):
    """签到。接口按“昨天是否签过”计算连续天数，所以先把上一条临时改到昨天（或更早），签完再改回去。"""
    last = one('SELECT id, create_time FROM member_sign_in_record WHERE user_id = %s AND deleted = 0 ORDER BY id DESC LIMIT 1', MEMBERS[tail]['id'])
    if last:
        before = dt.datetime.fromisoformat(last['create_time']).date()
        if before == moment.date():  # 一大早执行时，“今天”的签到会落到昨晚
            return
        streak = before == moment.date() - DAY
        sql('UPDATE member_sign_in_record SET create_time = NOW() - INTERVAL %s DAY, update_time = update_time WHERE id = %s', 1 if streak else 3, last['id'])
    app(tail, 'POST', '/member/sign-in/record/create')
    if last:
        sql('UPDATE member_sign_in_record SET create_time = %s, update_time = update_time WHERE id = %s', last['create_time'], last['id'])


def browse(moment, tail, keys, favorite=None, cart=None):
    """逛一圈：看几个商品，可能收藏、加购物车。"""
    for key in keys:
        app(tail, 'GET', '/product/spu/get-detail', {'id': GOODS[key]['spu_id']})
    if favorite and not one('SELECT id FROM product_favorite WHERE user_id = %s AND spu_id = %s', MEMBERS[tail]['id'], GOODS[favorite]['spu_id']):
        app(tail, 'POST', '/product/favorite/create', {'spuId': GOODS[favorite]['spu_id']})
    if cart:
        app(tail, 'POST', '/trade/cart/add', {'skuId': cart[0], 'count': cart[1]})


# ========== 价格 ==========

def settle(member, lines, kind=NORMAL, coupon=None, points=False, delivery=EXPRESS, area=None, unit=None, point=0):
    """按后端的规则算价格：活动价 → 限时折扣或会员价 → 满减 → 优惠券 → 积分 → 运费 → 赠送积分。返回（汇总, 明细）。

    unit 是活动单价，point 是积分兑换时每件要的积分。
    """
    items = [dict(sku=SKUS[sku_id], count=count, price=SKUS[sku_id]['price'], discount=0, delivery=0, coupon=0, point=0, vip=0,
                  use_point=0, give_point=SKUS[sku_id]['give_integral']) for sku_id, count in lines]

    def pay(item):
        return item['price'] * item['count'] - item['discount'] + item['delivery'] - item['coupon'] - item['point'] - item['vip']

    def share(group, amount):
        """按实付金额分摊，最后一个取余数。"""
        whole, parts = sum(map(pay, group)), []
        for item in group[:-1]:
            parts.append(int(amount * (pay(item) / whole)))
        return parts + [amount - sum(parts)]

    def apply(group, field, amount):
        for item, part in zip(group, share(group, amount)):
            item[field] += part

    def rate(price, percent, scale):
        return (2 * price * percent + scale) // (2 * scale)  # 四舍五入

    free, gifts = False, {}
    if kind != NORMAL:
        for item in items:
            item['discount'] = pay(item) - unit * item['count']
            item['use_point'] = point * item['count']
    else:
        cuts = {row['sku_id']: row for row in rows('''SELECT sku_id, discount_type, discount_percent, discount_price FROM promotion_discount_product
            WHERE deleted = 0 AND activity_status = 0 AND activity_start_time < NOW() AND activity_end_time > NOW() AND sku_id IN %s''', tuple(i['sku']['id'] for i in items))}
        level = one('SELECT l.discount_percent AS p FROM member_user u JOIN member_level l ON l.id = u.level_id WHERE u.id = %s AND l.status = 0', member['id'])
        for item in items:
            cut, now = cuts.get(item['sku']['id']), pay(item)
            less = 0 if not cut else cut['discount_price'] * item['count'] if cut['discount_type'] == D.MINUS else now - rate(now, cut['discount_percent'], 10000)
            vip = now - rate(now, level['p'], 100) if level else 0
            item['discount' if less > vip else 'vip'] += max(less, vip)
        reward = next((row for row in rows('''SELECT condition_type, product_scope, product_scope_values, rules FROM promotion_reward_activity
            WHERE deleted = 0 AND status = 0 AND start_time < NOW() AND end_time > NOW() ORDER BY id DESC''') if matching(items, row)), None)
        if reward:
            group = matching(items, reward)
            reached = sum(map(pay, group)) if reward['condition_type'] == 10 else sum(item['count'] for item in group)
            rule = next((rule for rule in reversed(json.loads(reward['rules'])) if reached >= rule['limit']), None)
            if rule:
                apply(group, 'discount', rule['discountPrice'])
                if rule.get('point'):
                    apply(group, 'give_point', rule['point'])
                free, gifts = rule.get('freeDelivery'), rule.get('giveCouponTemplateCounts') or {}
        if coupon:
            group = matching(items, coupon)
            apply(group, 'coupon', coupon_price(coupon, sum(map(pay, group))))
    if points and kind != POINT:
        use = min(one('SELECT point FROM member_user WHERE id = %s', member['id'])['point'], 2000)
        parts = share(items, use)
        for item, part in zip(items, parts):
            item['point'], item['use_point'] = part, part  # 1 积分抵 1 分
    if delivery == EXPRESS and not free and sum(map(pay, items)) < shop.free_from:
        by_template = collections.defaultdict(list)
        for item in items:
            by_template[item['sku']['delivery_template_id']].append(item)
        fees = []
        for template, group in by_template.items():
            _, mode, near, remote, limit = D.TEMPLATES[template - 1]
            far = area in shop.remote
            amounts = [item['count'] * {1: 1, 2: item['sku']['weight'], 3: item['sku']['volume']}[mode] for item in group]
            if limit and not far and sum(amounts) >= limit[0] and sum(map(pay, group)) >= limit[1]:
                continue
            start, first, step, more = remote if far else near
            fee = first + (0 if sum(amounts) <= start else math.ceil((sum(amounts) - start) / step) * more)
            parts = [int(fee * (amount / sum(amounts))) for amount in amounts[:-1]]
            fees += zip(group, parts + [fee - sum(parts)])
        for item, fee in fees:
            item['delivery'] = fee
    total = {'total': sum(i['price'] * i['count'] for i in items), 'pay': sum(map(pay, items)), 'count': sum(i['count'] for i in items), 'gifts': gifts}
    if total['pay'] > 0:
        apply(items, 'give_point', total['pay'] // 100)
    for item in items:
        item['pay'] = pay(item)
    for field in ('discount', 'delivery', 'coupon', 'point', 'vip', 'use_point', 'give_point'):
        total[field] = sum(item[field] for item in items)
    return total, items


def matching(items, rule):
    """优惠范围内的明细。"""
    values = {int(value) for value in str(rule['product_scope_values'] or '').split(',') if value}
    field = {D.SPU: 'spu_id', D.CATEGORY: 'category_id'}.get(rule['product_scope'])
    return items if not field else [item for item in items if item['sku'][field] in values]


def coupon_price(coupon, amount):
    if coupon['discount_type'] == D.MINUS:
        return coupon['discount_price']
    less = amount - amount * coupon['discount_percent'] // 100
    return less if coupon['discount_limit_price'] is None else min(less, coupon['discount_limit_price'])


def choose_coupon(moment, member, lines, area):
    """手里有能用的券就用最划算的一张，没有就去领一张再用；都不合适返回 None。"""
    _, items = settle(member, lines, area=area)

    def value(coupon):
        group = matching(items, coupon)
        amount = sum(item['pay'] - item['delivery'] for item in group)
        less = coupon_price(coupon, amount)
        return less if group and coupon['use_price'] <= amount and less < amount else 0

    # 按日期生效的券，后端存的结束时间是临时的，这里按计划的日期排除
    closed = tuple(IDS['coupon'][item['key']] for item in D.COUPONS if item['dates'] and item['key'] in IDS['coupon']
                   and not at(shop.today + item['dates'][0] * DAY, '00:00') <= moment <= at(shop.today + item['dates'][1] * DAY, '23:59'))
    fields = 'use_price, product_scope, product_scope_values, discount_type, discount_percent, discount_price, discount_limit_price'
    held = rows(f'''SELECT c.id, {', '.join('c.' + field for field in fields.split(', '))} FROM promotion_coupon c JOIN promotion_coupon_template t ON t.id = c.template_id
        WHERE c.deleted = 0 AND c.user_id = %s AND c.status = 1 AND c.template_id NOT IN %s AND (t.validity_type = 1 OR c.create_time + INTERVAL t.fixed_end_term DAY > %s)''',
                member['id'], closed or (0,), moment)
    best = max(held, key=value, default=None)
    if best and value(best):
        return best
    templates = rows(f'''SELECT id, {fields} FROM promotion_coupon_template t WHERE deleted = 0 AND status = 0 AND take_type = 1 AND take_count < total_count AND id NOT IN %s
        AND (SELECT COUNT(*) FROM promotion_coupon c WHERE c.template_id = t.id AND c.user_id = %s) < take_limit_count''', closed or (0,), member['id'])
    best = max(templates, key=value, default=None)
    if not best or not value(best):
        return None
    app(member['tail'], 'POST', '/promotion/coupon/take', {'templateId': best['id']})
    stamp(moment - 5 * MINUTE)
    return one(f'SELECT id, {fields} FROM promotion_coupon WHERE user_id = %s AND template_id = %s ORDER BY id DESC LIMIT 1', member['id'], best['id'])


# ========== 订单 ==========

def place(moment, order):
    """下单，然后安排付款、取消或超时。"""
    member, lines, kind = MEMBERS[order['member']], order['lines'], order.get('kind', NORMAL)
    order['rng'] = rng = random.Random(f'{moment:%m-%d} {order["member"]} {lines}')  # 每笔订单用自己的随机数，重跑时结果一样
    if kind == NORMAL:
        for key in {SKUS[sku_id]['key'] for sku_id, _ in lines}:
            app(member['tail'], 'GET', '/product/spu/get-detail', {'id': GOODS[key]['spu_id']})
    store = order.get('store')
    delivery = PICK_UP if store else EXPRESS
    address = member['addresses'][-1] if order.get('second') and len(member['addresses']) > 1 else member['addresses'][0]
    coupon = choose_coupon(moment, member, lines, address['area']) if order.get('coupon') and kind == NORMAL else None
    points = bool(coupon and not store and order.get('points') and (one('SELECT point FROM member_user WHERE id = %s', member['id'])['point'] or 0) >= 100)
    total, items = settle(member, lines, kind, coupon, points, delivery, address['area'], order.get('unit'), order.get('point', 0))
    check(total['pay'] >= 0, f'订单金额不对：{order}')
    if kind == NORMAL:
        verify(member, lines, coupon, points, delivery, address, store, total)
    if coupon and not store:
        made = app(member['tail'], 'POST', '/trade/order/create', {
            'items': [{'skuId': sku_id, 'count': count} for sku_id, count in lines], 'couponId': coupon['id'], 'pointStatus': points,
            'deliveryType': delivery, 'addressId': address['id'], 'remark': order.get('remark', '')})
        order.update(id=made['id'], pay_order=made['payOrderId'])
        stamp(moment)  # 先补上接口漏填的字段，后面的步骤才走得通
    else:
        write_order(moment, member, order, kind, total, items, coupon, delivery, address, store)
    order['pay'] = total['pay']
    path = order.get('path')
    if path == 'cancel':
        plan(moment + rng.randint(12, 70) * MINUTE, cancel, order)
    elif path == 'timeout':
        plan(moment + 120 * MINUTE, expire, order)
    elif path == 'reprice':
        plan(moment + 6 * MINUTE, reprice, order)
        plan(moment + 14 * MINUTE, pay, order)
    elif total['pay'] == 0:
        plan(ship_time(moment, rng), ship, order)
    elif path != 'unpaid':
        plan(moment + rng.randint(25, 420) * SECOND, pay, order)


def verify(member, lines, coupon, points, delivery, address, store, total):
    """和结算接口对一遍价格，规则有出入就停下来。"""
    query = {'pointStatus': str(points).lower(), 'deliveryType': delivery}
    for index, (sku_id, count) in enumerate(lines):
        query[f'items[{index}].skuId'], query[f'items[{index}].count'] = sku_id, count
    if coupon:
        query['couponId'] = coupon['id']
    query['pickUpStoreId' if store else 'addressId'] = store['id'] if store else address['id']
    price = app(member['tail'], 'GET', '/trade/order/settlement', query)['price']
    mine = {'totalPrice': total['total'], 'discountPrice': total['discount'], 'deliveryPrice': total['delivery'], 'couponPrice': total['coupon'],
            'pointPrice': total['point'], 'vipPrice': total['vip'], 'payPrice': total['pay']}
    check(all(price[name] == value for name, value in mine.items()), f'价格与结算接口不一致：算得 {mine}，接口 {price}，明细 {lines}')


def write_order(moment, member, order, kind, total, items, coupon, delivery, address, store):
    """下单接口不能用的情况：按接口会写入的内容补齐订单、明细、日志、支付单，并扣库存、积分、优惠券。"""
    me, free = member['id'], total['pay'] == 0
    boss = one('SELECT bind_user_id AS id FROM trade_brokerage_user WHERE id = %s AND bind_user_id > 0', me)
    receiver = {'receiver_name': address['name'], 'receiver_mobile': member['mobile'], 'receiver_area_id': address['area'], 'receiver_detail_address': address['detail']}
    if store:
        receiver = {'receiver_name': member['name'], 'receiver_mobile': member['mobile'], 'receiver_area_id': store['area'], 'receiver_detail_address': store['address'],
                    'pick_up_store_id': store['id'], 'pick_up_verify_code': str(order['rng'].randint(10000000, 99999999))}
    order['id'] = insert('trade_order', {
        'no': f'o{moment:%Y%m%d%H%M%S}0', 'type': kind, 'terminal': member['terminal'], 'user_id': me, 'user_ip': member['ip'], 'user_remark': order.get('remark', ''),
        'status': 10 if free else 0, 'product_count': total['count'], 'comment_status': 0, 'brokerage_user_id': boss and boss['id'], 'pay_status': int(free),
        'pay_time': moment if free else None, 'total_price': total['total'], 'discount_price': total['discount'], 'delivery_price': total['delivery'], 'adjust_price': 0,
        'pay_price': total['pay'], 'delivery_type': delivery, **receiver, 'refund_status': 0, 'refund_price': 0, 'coupon_id': coupon['id'] if coupon else 0,
        'coupon_price': total['coupon'], 'use_point': total['use_point'], 'point_price': total['point'], 'give_point': total['give_point'], 'refund_point': 0,
        'vip_price': total['vip'], 'give_coupon_template_counts': json.dumps(total['gifts']), 'create_time': moment, **order.get('links', {})}, by=me)[0]
    insert('trade_order_item', [{
        'user_id': me, 'order_id': order['id'], 'spu_id': i['sku']['spu_id'], 'spu_name': i['sku']['name'], 'sku_id': i['sku']['id'],
        'properties': i['sku']['properties'], 'pic_url': i['sku']['pic_url'], 'count': i['count'], 'comment_status': 0, 'price': i['price'], 'discount_price': i['discount'],
        'delivery_price': i['delivery'], 'adjust_price': 0, 'pay_price': i['pay'], 'coupon_price': i['coupon'], 'point_price': i['point'], 'use_point': i['use_point'],
        'give_point': i['give_point'], 'vip_price': i['vip'], 'after_sale_status': 0, 'create_time': moment} for i in items], by=me)
    insert('trade_order_log', {'user_id': me, 'user_type': 1, 'order_id': order['id'], 'after_status': 10 if free else 0, 'operate_type': 1, 'content': '用户下单', 'create_time': moment}, by=me)
    changes = [f'''UPDATE product_sku SET stock = stock - {i['count']}, sales_count = COALESCE(sales_count, 0) + {i['count']}, update_time = update_time WHERE id = {i['sku']['id']};
        UPDATE product_spu SET stock = stock - {i['count']}, sales_count = COALESCE(sales_count, 0) + {i['count']}, update_time = update_time WHERE id = {i['sku']['spu_id']}''' for i in items]
    if coupon:
        changes.append(f"UPDATE promotion_coupon SET status = 2, use_order_id = {order['id']}, use_time = '{moment}', update_time = '{moment}' WHERE id = {coupon['id']}")
    sql(';'.join(changes))
    if total['use_point']:
        left = one('SELECT point FROM member_user WHERE id = %s', me)['point'] - total['use_point']
        sql('UPDATE member_user SET point = %s, update_time = %s WHERE id = %s', left, moment, me)
        insert('member_point_record', {'user_id': me, 'biz_id': str(order['id']), 'biz_type': 11, 'title': '订单积分抵扣', 'description': f'下单使用 {total["use_point"]} 积分',
                                       'point': -total['use_point'], 'total_point': left, 'create_time': moment}, by=me)
    if not free:
        order['pay_order'] = write_pay_order(moment, 'mall', order['id'], items[0]['sku']['name'], total['pay'], me, 1, member['ip'])
        sql('UPDATE trade_order SET pay_order_id = %s, update_time = update_time WHERE id = %s', order['pay_order'], order['id'])


def write_pay_order(moment, key, merchant_id, subject, price, owner, user_type, ip):
    urls = {'mall': APP + '/trade/order/update-paid', 'demo': HOST + '/admin-api/pay/demo-order/update-paid', 'cashier': APP + '/cashier/pay-notify'}
    return insert('pay_order', {
        'app_id': IDS['app'][key], 'merchant_order_id': str(merchant_id), 'subject': subject[:32], 'body': subject[:128], 'notify_url': urls[key], 'price': price,
        'channel_fee_rate': 0, 'channel_fee_price': 0, 'status': 0, 'user_ip': ip, 'user_id': owner, 'user_type': user_type, 'expire_time': shop.begin + DAY,
        'success_time': None, 'notify_time': None, 'refund_price': 0, 'create_time': moment}, by=owner)[0]


def cancel(moment, order):
    app(order['member'], 'DELETE', '/trade/order/cancel', {'id': order['id']})


def expire(moment, order):
    """超时未付：借用会员取消的接口退回库存和优惠券，再改成系统自动取消。"""
    cancel(moment, order)
    sql('''UPDATE trade_order SET cancel_type = 10 WHERE id = %s;
           UPDATE trade_order_log SET user_id = 0, user_type = 0, operate_type = 41, content = '到期未支付，系统自动取消订单' WHERE order_id = %s AND operate_type = 40''',
        order['id'], order['id'])


def reprice(moment, order):
    """付款前商家改价。"""
    less = -(order['pay'] // 1000 * 100) or -100
    api(ADMIN, 'PUT', '/trade/order/update-price', {'id': order['id'], 'adjustPrice': less})


def pay(moment, order):
    """模拟渠道付款，等通知回写到订单。"""
    app(order['member'], 'POST', '/pay/order/submit', {'id': order['pay_order'], 'channelCode': 'mock'})
    wait_notified(1, order['pay_order'])
    check(one('SELECT pay_status FROM trade_order WHERE id = %s', order['id'])['pay_status'] == 1, f'订单 {order["id"]} 付款后状态没有变化')
    if order.get('paid'):
        order['paid'](moment, order)
    elif not order.get('hold'):
        arrange(moment, order)
    if order.get('seller_remark'):
        plan(handled(moment, 25), lambda _: api(ADMIN, 'PUT', '/trade/order/update-remark', {'id': order['id'], 'remark': order['seller_remark']}))


def arrange(moment, order):
    """付款之后：自提的等核销，快递的等发货。"""
    rng = order['rng']
    if order.get('store'):
        plan(at(moment.date() + rng.choice((0, 1, 1, 2)) * DAY, some_time(rng, 10, 17)), pick_up, moment, order)
    elif order.get('after_sale'):  # 当天发、次日到，给后面的售后留出时间
        plan(at(moment.date(), some_time(rng, 16, 16)), ship, order)
    else:
        plan(ship_time(moment, rng), ship, order)


def ship_time(moment, rng):
    """仓库工作日发货：下午三点前付款当天发，之后的下个工作日上午发。"""
    today = moment.date()
    if lib.is_workday(today) and moment < at(today, '15:00'):
        return at(today, some_time(rng, 16, 17))
    return at(lib.next_workday(today), some_time(rng, 10, 10))


def pick_up(moment, paid, order):
    if moment <= paid:  # 当天付款太晚，改到第二天
        return plan(moment + DAY, pick_up, paid, order)
    code = one('SELECT pick_up_verify_code AS code FROM trade_order WHERE id = %s', order['id'])['code']
    api(ADMIN, 'PUT', '/trade/order/pick-up-by-verify-code', params={'pickUpVerifyCode': code})
    received(moment, order)


def ship(moment, order):
    if one('SELECT status FROM trade_order WHERE id = %s', order['id'])['status'] != 10:
        return
    rng = order['rng']
    _, name, _, prefix, _ = rng.choice([item for item in D.EXPRESSES if item[-1]])
    number = f'{prefix}{moment:%y%m%d}{order["id"]:05d}'
    sql('UPDATE trade_order SET status = 20, logistics_id = %s, logistics_no = %s, delivery_time = %s, updater = %s, update_time = %s WHERE id = %s',
        IDS['express'][name], number, moment, str(user_id(ADMIN)), moment, order['id'])
    insert('trade_order_log', {'user_id': user_id(ADMIN), 'user_type': 2, 'order_id': order['id'], 'before_status': 10, 'after_status': 20, 'operate_type': 20,
                               'content': f'已发货，快递公司：{name}，快递单号：{number}', 'create_time': moment})
    if order.get('after_sale'):
        plan(at(moment.date() + DAY, some_time(rng, 11, 18)), receive, order, False)
    elif rng.random() < .12:
        plan(moment + 14 * DAY, receive, order, True)
    else:
        plan(at(moment.date() + rng.randint(2, 4) * DAY, some_time(rng, 11, 20)), receive, order, False)


def receive(moment, order, automatic):
    if one('SELECT status FROM trade_order WHERE id = %s', order['id'])['status'] != 20:
        return
    app(order['member'], 'PUT', f'/trade/order/receive?id={order["id"]}')
    if automatic:
        sql("UPDATE trade_order_log SET user_id = 0, user_type = 0, operate_type = 31, content = '到期未收货，系统自动确认收货' WHERE order_id = %s AND operate_type = 30", order['id'])
    received(moment, order)


def received(moment, order):
    rng = order['rng']
    if not order.get('after_sale') and rng.random() < .62:
        plan(at(moment.date() + rng.randint(1, 5) * DAY, some_time(rng, 9, 21)), review, order)


def review(moment, order):
    """评价订单里的每个商品；准备好的评价每条只用一次，没有合适内容就不评。"""
    items = rows('SELECT i.id, i.sku_id FROM trade_order_item i WHERE i.order_id = %s AND i.after_sale_status = 0', order['id'])
    keys = [SKUS[item['sku_id']]['key'] for item in items]
    if not items or any(not shop.comments.get(key) for key in keys) or len(set(keys)) < len(keys):
        return
    for item, key in zip(items, keys):
        content, description, benefit, reply = shop.comments[key].pop(0)
        comment = app(order['member'], 'POST', '/trade/order/item/create-comment', {
            'anonymous': order['rng'].random() < .15, 'orderItemId': item['id'], 'descriptionScores': description, 'benefitScores': benefit, 'content': content, 'picUrls': []})
        if reply:
            plan(handled(moment, 90), lambda _, comment=comment, reply=reply: api(ADMIN, 'PUT', '/product/comment/reply', {'id': comment, 'replyContent': reply}))


# ========== 售后 ==========

def after_sale(moment, order, way, stage, reason, description, note):
    """申请售后，并按最终要停留的阶段安排后面的步骤。"""
    item = one('SELECT id, pay_price, count FROM trade_order_item WHERE order_id = %s ORDER BY id LIMIT 1', order['id'])
    price = item['pay_price'] if way == 20 or order.get('hold') else max(100, item['pay_price'] // 1000 * 100)  # 收货后只退款的，退一部分
    member = order['member']
    sale = app(member, 'POST', '/trade/after-sale/create', {
        'orderItemId': item['id'], 'way': way, 'refundPrice': price, 'applyReason': reason, 'applyDescription': description, 'applyPicUrls': []})
    order['sale'] = sale

    def agree(at_time):
        api(ADMIN, 'PUT', '/trade/after-sale/agree', params={'id': sale})
        if way == 10:
            return stage == 'done' and plan(handled(at_time, 45), refund)
        if stage == 'cancel':
            plan(at_time + dt.timedelta(hours=20), lambda _: app(member, 'DELETE', '/trade/after-sale/cancel', {'id': sale}))
        elif stage != 'agreed':
            plan(handled(at_time, 500), give_back)

    def give_back(at_time):
        name = order['rng'].choice(['示例速运', '飞鹭快递'])
        prefix = next(item[3] for item in D.EXPRESSES if item[1] == name)
        app(member, 'PUT', '/trade/after-sale/delivery', {'id': sale, 'logisticsId': IDS['express'][name], 'logisticsNo': f'{prefix}{at_time:%y%m%d}9{sale:04d}'})
        if stage in ('refund', 'done'):
            plan(handled(at_time, 1100), take_back)
        elif stage == 'refuse':
            plan(handled(at_time, 1100), lambda _: api(ADMIN, 'PUT', '/trade/after-sale/refuse', params={'id': sale, 'refuseMemo': note}))

    def take_back(at_time):
        api(ADMIN, 'PUT', '/trade/after-sale/receive', params={'id': sale})
        if stage == 'done':
            plan(handled(at_time, 60), refund)

    def refund(_):
        api(ADMIN, 'PUT', '/trade/after-sale/refund', params={'id': sale})
        wait_notified(2, one('SELECT pay_refund_id AS id FROM trade_after_sale WHERE id = %s', sale)['id'])

    if stage == 'disagree':
        plan(handled(moment, 120), lambda _: api(ADMIN, 'PUT', '/trade/after-sale/disagree', {'id': sale, 'auditReason': note}))
    elif stage != 'wait':
        plan(handled(moment, 90), agree)


# ========== 拼团、砍价 ==========

def plan_group(code, day, clock, tails, result):
    """一个拼团：团长先付款，其他人隔一阵加入；成团后发货，过期不成团的退款。"""
    activity = next(item for item in D.COMBINATIONS if item[0] == code)
    _, _, key, size, percent, _, _, hours, _, _ = activity
    sku = shop.rng.choice(GOODS[key]['skus'])
    group = {'orders': [], 'head': None}
    first = when(day, clock)

    def joined(moment, order):
        record = one('SELECT id, head_id, status FROM promotion_combination_record WHERE order_id = %s', order['id'])
        group['orders'].append(order)
        group['head'] = group['head'] or record['id']
        if record['status'] == 1:
            for each in group['orders']:
                arrange(moment, each)

    def join(moment, tail):
        place(moment, {'member': tail, 'lines': [(sku['id'], 1)], 'kind': COMBINATION, 'unit': sku['price'] * percent // 1000 * 10, 'paid': joined,
                       'links': {'combination_activity_id': IDS['combination'][code], 'combination_head_id': group['head'] or 0}})

    def fail(moment):
        for order in group['orders']:
            close_group_order(moment, order)
        sql('UPDATE promotion_combination_record SET status = 2, end_time = %s, update_time = %s WHERE id = %s OR head_id = %s', moment, moment, group['head'], group['head'])

    def fill(moment):
        """到期虚拟成团：补上虚拟成员，团长照常发货。"""
        head = one('SELECT * FROM promotion_combination_record WHERE id = %s', group['head'])
        short = head['user_size'] - head['user_count']
        copied = {name: value for name, value in head.items() if name not in ('id', 'creator', 'updater', 'create_time', 'update_time', 'tenant_id', 'deleted')}
        insert('promotion_combination_record', [{**copied, 'head_id': head['id'], 'count': 0, 'user_id': 0, 'nickname': '', 'avatar': '', 'order_id': 0, 'create_time': moment}] * short)
        sql('UPDATE promotion_combination_record SET status = 1, virtual_group = 1, user_count = user_size, end_time = %s, update_time = %s WHERE id = %s OR head_id = %s',
            moment, moment, head['id'], head['id'])
        for order in group['orders']:
            arrange(moment, order)

    for number, tail in enumerate(tails):
        plan(first + number * shop.rng.randint(45, 140) * MINUTE, join, tail)
    if result in ('failed', 'virtual'):
        plan(first + dt.timedelta(hours=hours, minutes=10), fail if result == 'failed' else fill)


def close_group_order(moment, order):
    """拼团失败：取消订单、整单退款，内容与定时任务一致。"""
    row = one('''SELECT o.id, o.user_id, o.user_ip, o.pay_price, o.give_point, o.pay_order_id, i.sku_id, i.spu_id, i.count, p.no, p.channel_id, p.channel_order_no
        FROM trade_order o JOIN trade_order_item i ON i.order_id = o.id JOIN pay_order p ON p.id = o.pay_order_id WHERE o.id = %s''', order['id'])
    reason = '拼团关闭'
    refund = insert('pay_refund', {
        'no': f'R{moment:%Y%m%d%H%M%S}0{row["id"]}', 'app_id': IDS['app']['mall'], 'channel_id': row['channel_id'], 'channel_code': 'mock', 'order_id': row['pay_order_id'], 'order_no': row['no'],
        'merchant_order_id': str(row['id']), 'merchant_refund_id': f'order-{row["id"]}', 'notify_url': HOST + '/admin-api/trade/after-sale/update-refunded', 'status': 10,
        'pay_price': row['pay_price'], 'refund_price': row['pay_price'], 'reason': reason, 'user_ip': row['user_ip'], 'user_id': row['user_id'], 'user_type': 1,
        'channel_order_no': row['channel_order_no'], 'channel_refund_no': 'MOCK-R', 'success_time': moment, 'channel_notify_data': '{}', 'create_time': moment}, by=row['user_id'])[0]
    task = insert('pay_notify_task', {
        'app_id': IDS['app']['mall'], 'type': 2, 'data_id': refund, 'merchant_order_id': str(row['id']), 'merchant_refund_id': f'order-{row["id"]}', 'status': 10, 'next_notify_time': moment,
        'last_execute_time': moment, 'notify_times': 1, 'max_notify_times': 9, 'notify_url': HOST + '/admin-api/trade/after-sale/update-refunded', 'create_time': moment})[0]
    insert('pay_notify_log', {'task_id': task, 'notify_times': 1, 'response': '{"code":0,"msg":"","data":true}', 'status': 10, 'create_time': moment})
    user = one('SELECT point, experience FROM member_user WHERE id = %s', row['user_id'])
    given = min(row['give_point'], user['point'])
    earned = min(row['pay_price'], user['experience'])
    sql(f'''UPDATE pay_order SET status = 20, refund_price = price, update_time = '{moment}' WHERE id = {row['pay_order_id']};
        UPDATE trade_order SET status = 40, cancel_type = 40, cancel_time = '{moment}', refund_status = 20, refund_price = pay_price, update_time = '{moment}' WHERE id = {row['id']};
        UPDATE product_sku SET stock = stock + {row['count']}, sales_count = sales_count - {row['count']}, update_time = update_time WHERE id = {row['sku_id']};
        UPDATE product_spu SET stock = stock + {row['count']}, sales_count = sales_count - {row['count']}, update_time = update_time WHERE id = {row['spu_id']};
        UPDATE member_user SET point = point - {given}, experience = experience - {earned}, update_time = '{moment}' WHERE id = {row['user_id']}''')
    insert('trade_order_log', {'user_id': 0, 'user_type': 0, 'order_id': row['id'], 'before_status': 10, 'after_status': 40, 'operate_type': 40, 'content': '取消订单', 'create_time': moment})
    insert('member_point_record', {'user_id': row['user_id'], 'biz_id': str(row['id']), 'biz_type': 22, 'title': '订单积分奖励（整单取消）', 'description': f'订单取消，退还 {given} 积分',
                                   'point': -given, 'total_point': user['point'] - given, 'create_time': moment}, by=row['user_id'])
    insert('member_experience_record', {'user_id': row['user_id'], 'biz_id': str(row['id']), 'biz_type': 12, 'title': '下单奖励（整单取消）', 'description': f'取消订单获得 {-earned} 经验',
                                        'experience': -earned, 'total_experience': user['experience'] - earned, 'create_time': moment}, by=row['user_id'])
    for record in rows('''SELECT r.id, r.user_id, r.price FROM trade_brokerage_record r JOIN trade_order_item i ON i.id = CAST(r.biz_id AS UNSIGNED)
            WHERE r.biz_type = '1' AND r.status = '0' AND i.order_id = %s''', row['id']):
        sql("UPDATE trade_brokerage_record SET status = '2', update_time = %s WHERE id = %s; UPDATE trade_brokerage_user SET frozen_price = frozen_price - %s, update_time = %s WHERE id = %s",
            moment, record['id'], record['price'], moment, record['user_id'])


def plan_bargain(code, tail, day, clock, helpers, result):
    """一次砍价：发起、好友助力，砍成的可能下单。"""
    _, _, key, value, *_ = next(item for item in D.BARGAINS if item[0] == code)
    first, record = when(day, clock), {}

    def start(moment):
        record['id'] = app(tail, 'POST', '/promotion/bargain-record/create', {'activityId': IDS['bargain'][code]})

    def helped(moment, friend):
        app(friend, 'POST', '/promotion/bargain-help/create', {'recordId': record['id']})

    def buy(moment):
        found = one('SELECT status, bargain_price, activity_id, sku_id FROM promotion_bargain_record WHERE id = %s', record['id'])
        check(found['status'] == 2, f'砍价 {record["id"]} 助力满了还没有成功')
        order = {'member': tail, 'lines': [(found['sku_id'], 1)], 'kind': BARGAIN, 'unit': found['bargain_price'],
                 'links': {'bargain_activity_id': found['activity_id'], 'bargain_record_id': record['id']}}
        place(moment, order)
        sql('''UPDATE promotion_bargain_record SET order_id = %s, update_time = update_time WHERE id = %s;
               UPDATE promotion_bargain_activity SET stock = stock - 1, update_time = update_time WHERE id = %s''', order['id'], record['id'], found['activity_id'])

    plan(first, start)
    gap = 0
    for friend in helpers:
        gap += shop.rng.randint(6, 40)
        plan(first + gap * MINUTE, helped, friend)
    if result == 'ordered':
        plan(first + (gap + 25) * MINUTE, buy)


# ========== 钱包、提现、对话 ==========

def recharge(moment, tail, package, refund_after):
    body = {'payPrice': package} if isinstance(package, int) else {'packageId': IDS['package'][package]}
    made = app(tail, 'POST', '/pay/wallet-recharge/create', body)
    app(tail, 'POST', '/pay/order/submit', {'id': made['payOrderId'], 'channelCode': 'mock'})
    wait_notified(1, made['payOrderId'])

    def give_back(_):
        api(ADMIN, 'POST', '/pay/wallet-recharge/refund', params={'id': made['id']})
        wait_notified(2, one('SELECT pay_refund_id AS id FROM pay_wallet_recharge WHERE id = %s', made['id'])['id'])

    if refund_after:
        plan(moment + refund_after * DAY, give_back)


def unfreeze(moment):
    """每天凌晨解冻到期的佣金，和定时任务做的一样。"""
    due = rows("SELECT id, user_id, price FROM trade_brokerage_record WHERE status = '0' AND unfreeze_time <= %s", f'{moment}')
    for record in due:
        sql('''UPDATE trade_brokerage_record SET status = '1', unfreeze_time = %s, update_time = %s WHERE id = %s;
               UPDATE trade_brokerage_user SET frozen_price = frozen_price - %s, brokerage_price = brokerage_price + %s, update_time = %s WHERE id = %s''',
            f'{moment}', moment, record['id'], record['price'], record['price'], moment, record['user_id'])


def withdraw(moment, percent, result):
    """佣金提现，由可提现最多的推广员申请；刚被驳回的人先重新申请。申请接口没有给非空的 total_price 赋值，总会报错，所以申请写 SQL，审核仍走接口。"""
    found = one('''SELECT u.id, u.brokerage_price AS balance, (SELECT status FROM trade_brokerage_withdraw l WHERE l.user_id = u.id ORDER BY l.id DESC LIMIT 1) AS latest
        FROM trade_brokerage_user u LEFT JOIN trade_brokerage_withdraw w ON w.user_id = u.id WHERE u.brokerage_price >= 2000
        GROUP BY u.id HAVING COALESCE(SUM(w.status = 0), 0) = 0 ORDER BY latest = 20 DESC, balance / (1 + COUNT(w.id)) DESC LIMIT 1''')
    if not found:
        return shop.skipped.append(f'提现 {moment:%m-%d}：没有人的可提现佣金满 20 元')
    member = next(m for m in MEMBERS.values() if m['id'] == found['id'])
    me, tail, balance, kind = member['id'], member['tail'], found['balance'], D.PAYEES[member['tail']]
    price = max(1000, balance * percent // 10000 * 100)
    made = insert('trade_brokerage_withdraw', {
        'user_id': me, 'price': price, 'fee_price': (price + 50) // 100, 'total_price': balance, 'type': kind, 'status': 0, 'user_name': member['name'], 'qr_code_url': shop.pic['payee'], 'create_time': moment}, by=me)[0]
    insert('trade_brokerage_record', {'user_id': me, 'biz_id': str(made), 'biz_type': '2', 'title': '提现申请', 'price': -price, 'total_price': balance, 'status': '1', 'frozen_days': 0,
                                      'description': f'提现申请扣除佣金 {price / 100:.2f}', 'create_time': moment}, by=me)
    sql('UPDATE trade_brokerage_user SET brokerage_price = brokerage_price - %s, update_time = %s WHERE id = %s', price, moment, me)
    if result == 'done':
        plan(handled(moment, 200), lambda _: api(ADMIN, 'PUT', '/trade/brokerage-withdraw/approve', params={'id': made}))
    elif result == 'reject':
        reason = D.REJECT_REASONS[made % len(D.REJECT_REASONS)]
        plan(handled(moment, 200), lambda _: api(ADMIN, 'PUT', '/trade/brokerage-withdraw/reject', {'id': made, 'auditReason': reason}))


def plan_chat(tail, day, clock, lines, answered):
    """一段客服对话，每句隔几分钟。"""
    moment = when(day, clock)
    gap = min(4 * MINUTE, max((shop.now - moment) / (len(lines) + 1), dt.timedelta(seconds=1)))

    def say(_, who, kind, content):
        body = {'contentType': {'text': 1, 'product': 10, 'order': 11}[kind], 'content': message(tail, kind, content)}
        if who == 'm':
            app(tail, 'POST', '/promotion/kefu-message/send', body)
        else:
            talk = one('SELECT id FROM promotion_kefu_conversation WHERE user_id = %s', MEMBERS[tail]['id'])['id']
            api(ADMIN, 'PUT', '/promotion/kefu-message/update-read-status', params={'conversationId': talk})
            api(ADMIN, 'POST', '/promotion/kefu-message/send', {'conversationId': talk, **body})

    def read(_):
        talk = one('SELECT id FROM promotion_kefu_conversation WHERE user_id = %s', MEMBERS[tail]['id'])['id']
        api(ADMIN, 'PUT', '/promotion/kefu-message/update-read-status', params={'conversationId': talk})
        app(tail, 'PUT', '/promotion/kefu-message/update-read-status?conversationId=' + str(talk))

    for number, line in enumerate(lines):
        plan(moment + number * gap, say, *line)
    if answered:
        plan(moment + len(lines) * gap, read)


def message(tail, kind, content):
    """客服消息的内容格式，与会员端发送的一致。"""
    if kind == 'text':
        return json.dumps({'text': content}, ensure_ascii=False)
    if kind == 'product':
        goods = GOODS[content]
        row = one('SELECT price, market_price, stock, sales_count FROM product_spu WHERE id = %s', goods['spu_id'])
        return json.dumps({'spuId': goods['spu_id'], 'picUrl': shop.pic[content], 'price': row['price'], 'marketPrice': row['market_price'], 'salesCount': row['sales_count'],
                           'stock': row['stock'], 'spuName': goods['name'], 'introduction': goods['intro']}, ensure_ascii=False)
    order = one('''SELECT id, no, status, delivery_type, product_count, pay_price, comment_status FROM trade_order o WHERE user_id = %s
        AND EXISTS (SELECT 1 FROM trade_order_item WHERE order_id = o.id AND spu_id = %s) ORDER BY id DESC LIMIT 1''', MEMBERS[tail]['id'], GOODS[content]['spu_id'])
    check(order, f'会员 {tail} 没有买过 {content}，不能发送订单消息')
    items = rows('SELECT id, spu_id, spu_name, pic_url, price, count, properties FROM trade_order_item WHERE order_id = %s', order['id'])
    return json.dumps({'id': order['id'], 'no': order['no'], 'status': order['status'], 'deliveryType': order['delivery_type'], 'productCount': order['product_count'], 'payPrice': order['pay_price'],
                       'commentStatus': bool(order['comment_status']), 'items': [
                           {'id': i['id'], 'spuId': i['spu_id'], 'spuName': i['spu_name'], 'picUrl': i['pic_url'], 'price': i['price'], 'count': i['count'],
                            'properties': [{'valueName': p['valueName']} for p in json.loads(i['properties'] or '[]')]} for i in items]}, ensure_ascii=False)


# ========== 安排 60 天 ==========

HOURS = (8, 9, 10, 10, 11, 11, 12, 13, 14, 14, 15, 15, 16, 17, 18, 19, 20, 20, 21, 21, 22)
COUNTS = {'gel-pen': 4, 'a5-notebook': 5, 'sticky': 5, 'wipes': 4, 'slide-folder': 5, 'a4-paper': 3, 'board-pen': 3, 'b5-notebook': 3, 'chair': 1, 'lamp': 1, 'hub': 1, 'mech-keyboard': 1}


def plan_people():
    for number, member in enumerate(D.members()):
        member['ip'] = f'{("203.0.113", "198.51.100", "192.0.2")[number % 3]}.{20 + number * 5}'
        clock = '08:05' if member['day'] == 0 else f'{shop.rng.randint(9, 20):02d}:{shop.rng.randint(0, 59):02d}'
        moment = when(member['day'], clock)
        if number and moment <= joined:  # 同一天注册的，也按手机尾号的先后，这样编号和尾号一一对应
            moment = joined + shop.rng.randint(5, 40) * MINUTE
        joined = moment
        plan(moment, register, member)
    for tail, name, area, address in D.SECOND_ADDRESSES:
        plan(when(-24, '15:00') + tail % 7 * MINUTE, add_address, tail, name, area, address, False)
    for tail, day in D.PROMOTERS.items():
        plan(when(day, '10:30') + tail % 60 * MINUTE, promote, tail)
    for tail, days in D.SIGN_DAYS.items():
        for day in days:
            first = next(m['day'] for m in D.members() if m['tail'] == tail)
            plan(when(day, '22:20' if day == first else f'08:{tail % 50 + 5:02d}'), sign_in, tail)
    for day in range(-55, 1):
        plan(at(shop.today + day * DAY, '00:05'), unfreeze)


def plan_orders():
    """普通订单：工作日多、周末少，整体缓慢增长；最近两天各有几笔保证首页有数据。"""
    rng = shop.rng
    people = {m['tail']: m for m in D.members()}
    weights = {day: (1 if lib.is_workday(shop.today + day * DAY) else .5) * (1 + (day + 58) / 60) * rng.uniform(.75, 1.25) for day in range(-58, 1)}
    chosen = [day for day, weight in weights.items() for _ in range(int(160 * weight / sum(weights.values()) + rng.random()))] + [-1, -1, 0, 0, 0, 0]
    on_sale = [spu for spu in D.SPUS if spu['hot'] and not spu.get('status')]
    stores = {s[0]: {'id': IDS['store'][s[0]], 'area': s[3], 'address': s[4]} for s in D.STORES}
    nearby = {330106: '总部自提点', 330108: '滨江自提点', 330110: '余杭仓自提点'}

    def basket(member):
        found = {}
        for spu in rng.choices(on_sale, [s['hot'] for s in on_sale], k=rng.choice((1, 1, 1, 2, 2, 3))):
            most = COUNTS.get(spu['key'], 2)
            if member['group'] == '企业采购' and most > 1:
                most += 2
            found[rng.choice(GOODS[spu['key']]['skus'])['id']] = rng.randint(1, most)
        return list(found.items())

    for number, day in enumerate(chosen):
        known = [m for m in people.values() if m['day'] < day]
        member = rng.choices(known, [m['active'] for m in known])[0]
        lines = basket(member)
        local = member['area'] // 100 == 3301 and all(SKUS[sku]['key'] != 'chair' for sku, _ in lines)
        order = {'member': member['tail'], 'lines': lines, 'coupon': rng.random() < .6, 'points': rng.random() < .3, 'second': rng.random() < .4}
        if local and rng.random() < .4:
            order['store'] = stores[nearby[member['area']]]
        if rng.random() < .28:
            order['remark'] = rng.choice(D.ORDER_REMARKS)
        if rng.random() < .08:
            order['seller_remark'] = rng.choice(D.SELLER_REMARKS)
        if day < -1:
            order['path'] = rng.choices(('cancel', 'timeout', 'reprice', ''), (4, 5, 2, 89))[0]
        clock = f'{rng.choice(HOURS):02d}:{rng.randint(0, 59):02d}' if day < 0 else f'{8 + number % 5 * 2:02d}:{rng.randint(20, 50)}'
        plan(when(day, clock), place, order)

    # 待付款：两小时内下的单
    for minutes, tail, key, count in ((12, 6011, 'gift-pen', 2), (31, 6023, 'mouse', 1), (58, 6028, 'a5-notebook', 2), (96, 6020, 'laptop-stand', 1)):
        plan(shop.now - minutes * MINUTE, place, {'member': tail, 'lines': [(sku_of(key)['id'], count)], 'path': 'unpaid'})

    for tail, key, count, day, clock, store in D.PAID:
        order = {'member': tail, 'lines': [(sku_of(key)['id'], count)], 'hold': True}
        if store:
            order['store'] = stores[store]
        plan(when(day, clock), place, order)

    # 售后各阶段：给每一条单独配一笔订单
    for tail, key, count, day, apply_day, clock, way, stage, reason, description, note in D.AFTER_SALES:
        early = way == 10 and apply_day - day <= 1  # 还没发货就退款
        order = {'member': tail, 'lines': [(GOODS[key]['skus'][-1]['id'], count)], 'after_sale': True, 'hold': early, 'coupon': tail % 2 == 0}
        plan(when(day, '10:40') + tail % 40 * MINUTE, place, order)
        plan(when(apply_day, clock), after_sale, order, way, stage, reason, description, note)

    # 秒杀订单落在各自的场次里
    for name, key, start, end, percent, _, slots, _, off in D.SECKILLS:
        if off:
            continue
        hours = {'上午场': 10, '午后场': 13, '傍晚场': 18, '晚间场': 20}
        last = min(end, -1)  # 今天的时间是压缩过的，对不上场次
        for number, tail in enumerate(rng.sample([m['tail'] for m in people.values() if m['day'] < start], 5)):
            day = start + 1 + (last - start - 1) * number // 4
            sku = rng.choice(GOODS[key]['skus'])
            plan(when(day, f'{hours[slots[number % len(slots)]]}:{rng.randint(2, 58):02d}'), seckill_order, key, sku, tail, sku['price'] * percent // 1000 * 10)

    for tail, key, day, clock in D.POINT_ORDERS:
        plan(when(day, clock), point_order, tail, key)
    for item in D.COMBINATION_GROUPS:
        plan_group(*item)
    for item in D.BARGAIN_RECORDS:
        plan_bargain(*item)


def seckill_order(moment, key, sku, tail, price):
    activity = IDS['seckill'][key]
    place(moment, {'member': tail, 'lines': [(sku['id'], 1)], 'kind': SECKILL, 'unit': price, 'links': {'seckill_activity_id': activity}})
    sql('''UPDATE promotion_seckill_activity SET stock = stock - 1, update_time = update_time WHERE id = %s;
           UPDATE promotion_seckill_product SET stock = stock - 1, update_time = update_time WHERE activity_id = %s AND sku_id = %s''', activity, activity, sku['id'])


def point_order(moment, tail, key):
    _, value, point, price, *_ = next(item for item in D.POINT_GOODS if item[0] == key)
    if (one('SELECT point FROM member_user WHERE id = %s', MEMBERS[tail]['id'])['point'] or 0) < point:  # 积分不够，换一位积分最多的老顾客
        richest = one('SELECT u.id FROM member_user u WHERE u.point >= %s AND EXISTS (SELECT 1 FROM trade_order WHERE user_id = u.id) ORDER BY u.point DESC LIMIT 1', point)
        if not richest:
            return shop.skipped.append(f'积分兑换 {key} {moment:%m-%d}：没有人的积分够 {point}')
        tail = next(m['tail'] for m in MEMBERS.values() if m['id'] == richest['id'])
    activity = IDS['point'][key]
    place(moment, {'member': tail, 'lines': [(sku_of(key, value)['id'], 1)], 'kind': POINT, 'unit': price, 'point': point, 'links': {'point_activity_id': activity}})
    sql('UPDATE promotion_point_activity SET stock = stock - 1, update_time = update_time WHERE id = %s; UPDATE promotion_point_product SET stock = stock - 1, update_time = update_time WHERE activity_id = %s',
        activity, activity)


def plan_rest():
    """逛店、领券、充值、提现、客服、后台调整。"""
    rng = shop.rng
    people = D.members()
    keys, hot = zip(*[(s['key'], s['hot']) for s in D.SPUS if s['hot'] and not s.get('status')])
    for _ in range(170):
        member = rng.choices(people, [m['active'] + 2 for m in people])[0]
        if member['day'] >= 0:
            continue
        seen = list(dict.fromkeys(rng.choices(keys, hot, k=rng.randint(2, 5))))
        day = max(member['day'] + 1, -int(abs(rng.triangular(0, 58, 0))))
        favorite = seen[0] if rng.random() < .55 else None
        cart = (rng.choice(GOODS[seen[-1]]['skus'])['id'], rng.randint(1, 3)) if rng.random() < .35 else None
        plan(when(min(day, 0), f'{rng.choice(HOURS):02d}:{rng.randint(0, 59):02d}'), browse, member['tail'], seen, favorite, cart)

    def take(moment, tail, key):
        app(tail, 'POST', '/promotion/coupon/take', {'templateId': IDS['coupon'][key]})

    def give(moment, key, tails):
        api(ADMIN, 'POST', '/promotion/coupon/send', {'templateId': IDS['coupon'][key], 'userIds': [MEMBERS[tail]['id'] for tail in tails]})

    for key, day, tails in (('member-day', -24, (6003, 6008, 6013, 6020)), ('all-99', -20, (6005, 6010, 6017)), ('year-end', -1, (6001, 6006, 6014, 6021, 6029)),
                            ('all-199', -9, (6013, 6025, 6030)), ('paper', -3, (6019, 6033)), ('device', -5, (6032, 6028)), ('chair', -10, (6030,)), ('trial', -47, (6001, 6004))):
        for number, tail in enumerate(tails):
            plan(when(day, '12:10') + number * 17 * MINUTE, take, tail, key)
    for key, day, tails in (('sorry', -52, (6003,)), ('sorry', -18, (6001, 6006)), ('sorry', -4, (6014,)), ('return', -16, (6010, 6017, 6005)), ('return', -5, (6022, 6025))):
        plan(when(day, '16:15'), give, key, tails)
    for tail, day, clock, package, refund_after in D.RECHARGES:
        plan(when(day, clock), recharge, tail, package, refund_after)
    for day, clock, percent, result in D.WITHDRAWS:
        plan(when(day, clock), withdraw, percent, result)
    for tail, day, clock, amount, _ in D.BALANCE_CHANGES:
        plan(when(day, clock), lambda _, tail=tail, amount=amount: api(ADMIN, 'PUT', '/pay/wallet/update-balance', {'userId': MEMBERS[tail]['id'], 'balance': amount}))
    for tail, day, point in ((6008, -14, 200), (6012, -9, 300), (6018, -6, 100)):
        plan(when(day, '16:40'), lambda _, tail=tail, point=point: api(ADMIN, 'PUT', '/member/user/update-point', {'id': MEMBERS[tail]['id'], 'point': point}))
    plan(when(-11, '15:30'), lambda _: api(ADMIN, 'PUT', '/member/user/update-level', {
        'id': MEMBERS[6029]['id'], 'levelId': IDS['level']['银卡会员'], 'reason': '企业客户首单前申请，按年采购额预先调整'}))
    for chat in D.CHATS:
        plan_chat(*chat)
    for number, item in enumerate(D.DEMO_ORDERS):
        plan(when(item[3], item[4]), demo_order, *item)


# ========== 支付演示 ==========

def demo_order(moment, spu_id, name, price, day, clock, state):
    me = user_id(ADMIN)
    demo = insert('pay_demo_order', {'user_id': me, 'spu_id': spu_id, 'spu_name': name, 'price': price, 'pay_status': 0, 'refund_price': 0, 'create_time': moment})[0]
    order = write_pay_order(moment, 'demo', demo, name, price, me, 2, '192.0.2.10')
    sql('UPDATE pay_demo_order SET pay_order_id = %s, update_time = update_time WHERE id = %s', order, demo)
    if state == 'wait':
        return

    def paying(_):
        api(ADMIN, 'POST', '/pay/order/submit', {'id': order, 'channelCode': 'mock'})
        wait_notified(1, order)

    def give_back(_):
        api(ADMIN, 'PUT', '/pay/demo-order/refund', params={'id': demo})
        wait_notified(2, one('SELECT pay_refund_id AS id FROM pay_demo_order WHERE id = %s', demo)['id'])

    plan(moment + 2 * MINUTE, paying)
    if state == 'refund':
        plan(moment + 90 * MINUTE, give_back)


def write_transfers():
    """转账单、提现演示，以及门店收银两笔没有通知成功的收款。"""
    codes = {1: 'alipay_pc', 2: 'wx_lite', 3: 'wallet'}
    for number, (subject, price, name, account, kind, day, clock, state) in enumerate(D.DEMO_WITHDRAWS, 1):
        moment = when(day, clock)
        done = moment + 3 * MINUTE
        withdraw_id = insert('pay_demo_withdraw', {
            'subject': subject, 'price': price, 'user_name': name, 'user_account': account, 'type': kind, 'status': {'done': 10, 'closed': 20}.get(state, 0),
            'transfer_channel_code': codes[kind], 'transfer_time': done if state == 'done' else None,
            'transfer_error_msg': '收款账号未通过实名校验' if state == 'closed' else None, 'create_time': moment, 'update_time': done})[0]
        if state == 'wait':
            continue
        no = f'T{moment:%Y%m%d%H%M%S}{number}'
        transfer = insert('pay_transfer', {
            'no': no, 'app_id': IDS['app']['demo'], 'channel_id': IDS['channel']['demo'], 'channel_code': 'mock', 'user_id': user_id(ADMIN), 'user_type': 2,
            'merchant_transfer_id': str(withdraw_id), 'price': price, 'subject': subject, 'user_account': account, 'user_name': name, 'status': {'done': 10, 'closed': 20, 'processing': 5}[state],
            'notify_url': HOST + '/admin-api/pay/demo-withdraw/update-transferred', 'user_ip': '192.0.2.10', 'channel_transfer_no': f'MOCK-T-{no}' if state != 'closed' else None,
            'success_time': done if state == 'done' else None, 'channel_error_code': 'NAME_MISMATCH' if state == 'closed' else None,
            'channel_error_msg': '收款账号未通过实名校验' if state == 'closed' else None, 'create_time': moment + MINUTE, 'update_time': done})[0]
        sql('UPDATE pay_demo_withdraw SET pay_transfer_id = %s, update_time = update_time WHERE id = %s', transfer, withdraw_id)
        if state != 'processing':
            url = HOST + '/admin-api/pay/demo-withdraw/update-transferred'
            task = insert('pay_notify_task', {'app_id': IDS['app']['demo'], 'type': 3, 'data_id': transfer, 'merchant_transfer_id': str(withdraw_id), 'status': 10, 'next_notify_time': done,
                                              'last_execute_time': done, 'notify_times': 1, 'max_notify_times': 9, 'notify_url': url, 'create_time': done})[0]
            insert('pay_notify_log', {'task_id': task, 'notify_times': 1, 'response': '{"code":0,"msg":"","data":true}', 'status': 10, 'create_time': done})
    for number, (day, clock, subject, price, times, status) in enumerate((
            (-3, '16:20', '滨江自提点：人体工学椅补差价', 6000, 9, 20), (-1, '17:05', '总部自提点：保温杯换大号补差价', 2000, 4, 22), (0, '10:15', '总部自提点：礼盒加刻字', 3000, 1, 21)), 1):
        moment = when(day, clock)
        no = f'P{moment:%Y%m%d%H%M%S}8'
        order = write_pay_order(moment, 'cashier', f'BJ{moment:%Y%m%d}{number:02d}', subject, price, user_id(ADMIN), 2, '192.0.2.11')
        extension = insert('pay_order_extension', {'no': no, 'order_id': order, 'channel_id': IDS['channel']['cashier'], 'channel_code': 'mock', 'user_ip': '192.0.2.11', 'status': 10,
                                                   'channel_notify_data': '{}', 'create_time': moment})[0]
        sql('''UPDATE pay_order SET status = 10, channel_id = %s, channel_code = 'mock', success_time = %s, extension_id = %s, no = %s, channel_order_no = %s, channel_user_id = '', update_time = %s WHERE id = %s''',
            IDS['channel']['cashier'], moment, extension, no, f'MOCK-P-{no}', moment, order)
        steps = [min(moment + minutes * MINUTE, shop.now) for minutes in (0, 1, 2, 5, 15, 45, 105, 285, 645)][:times]
        task = insert('pay_notify_task', {'app_id': IDS['app']['cashier'], 'type': 1, 'data_id': order, 'merchant_order_id': f'BJ{moment:%Y%m%d}{number:02d}', 'status': status,
                                          'next_notify_time': steps[-1] + 60 * MINUTE, 'last_execute_time': steps[-1], 'notify_times': times, 'max_notify_times': 9,
                                          'notify_url': APP + '/cashier/pay-notify', 'create_time': moment, 'update_time': steps[-1]})[0]
        reply = '{"code":404,"msg":"请求地址不存在:app-api/cashier/pay-notify"}' if status != 22 else '连接收银系统超时'
        insert('pay_notify_log', [{'task_id': task, 'notify_times': n, 'response': reply, 'status': status if n == times else 22 if status == 22 else 21, 'create_time': step}
                                  for n, step in enumerate(steps, 1)])


# ========== 收尾 ==========

def finish_shop():
    """定时任务本来会做的事、统一单号、库存和计数。"""
    now = f'{shop.now:%Y-%m-%d %H:%M:%S}'
    for item in shop.ends:
        end_activity(*item)
    # 支付单的过期时间在重演时一直放在将来，否则付不了款；优惠券的有效期从领取那天算起
    for item in D.COUPONS:
        if item['dates'] and item['dates'][1] < 0:
            template, end = IDS['coupon'][item['key']], at(shop.today + item['dates'][1] * DAY, '23:59')
            sql('UPDATE promotion_coupon_template SET valid_end_time = %s, update_time = update_time WHERE id = %s; UPDATE promotion_coupon SET valid_end_time = %s, update_time = update_time WHERE template_id = %s',
                end, template, end, template)
    sql(f'''UPDATE pay_refund SET reason = IF(app_id = {IDS['app']['wallet']}, '充值退款', '演示订单退款'), update_time = update_time WHERE reason = '想退钱';
        UPDATE promotion_coupon c JOIN promotion_coupon_template t ON t.id = c.template_id AND t.validity_type = 2
            SET c.valid_start_time = c.create_time, c.valid_end_time = c.create_time + INTERVAL t.fixed_end_term DAY, c.update_time = c.update_time;
        UPDATE promotion_coupon SET status = 3, update_time = valid_end_time WHERE status = 1 AND valid_end_time < '{now}';
        UPDATE promotion_coupon_template t SET use_count = (SELECT COUNT(*) FROM promotion_coupon c WHERE c.template_id = t.id AND c.status = 2), update_time = update_time;
        UPDATE pay_order SET expire_time = create_time + INTERVAL 2 HOUR, update_time = update_time;
        UPDATE pay_order SET status = 30, update_time = expire_time WHERE status = 0 AND expire_time < '{now}';
        UPDATE promotion_combination_record r JOIN promotion_combination_activity a ON a.id = r.activity_id SET r.expire_time = r.start_time + INTERVAL a.limit_duration HOUR, r.update_time = r.update_time;
        UPDATE promotion_combination_record r JOIN promotion_combination_record h ON h.id = r.head_id SET r.start_time = h.start_time, r.expire_time = h.expire_time, r.update_time = r.update_time;
        UPDATE promotion_bargain_record r JOIN promotion_bargain_activity a ON a.id = r.activity_id SET r.status = 3, r.end_time = a.end_time, r.update_time = a.end_time WHERE r.status = 1 AND a.end_time < '{now}';
        UPDATE promotion_bargain_record r JOIN promotion_bargain_activity a ON a.id = r.activity_id SET r.end_time = a.end_time, r.update_time = r.update_time WHERE r.status = 1;
        UPDATE promotion_bargain_record r SET end_time = (SELECT MAX(create_time) FROM promotion_bargain_help h WHERE h.record_id = r.id), update_time = update_time WHERE status = 2''')
    renumber()
    # 盘点：有的售罄，有的进入警戒库存
    gone = tuple(sku['id'] for key, value in D.SOLD_OUT for sku in GOODS[key]['skus'] if value is None or value in sku['values'])
    low = tuple(GOODS[name]['spu_id'] for name in D.LOW_STOCK)
    sql(f'''UPDATE product_sku SET stock = 0, update_time = update_time WHERE id IN {lib.quote(gone)};
        UPDATE product_sku SET stock = 3 + id % 3, update_time = update_time WHERE spu_id IN {lib.quote(low)};
        UPDATE product_spu s SET stock = (SELECT SUM(stock) FROM product_sku k WHERE k.spu_id = s.id), update_time = update_time''')
    # 最近一次活动时间当作最后登录时间
    sql('''UPDATE member_user u SET login_ip = register_ip, login_date = GREATEST(u.create_time,
               COALESCE((SELECT MAX(create_time) FROM trade_order WHERE user_id = u.id), u.create_time),
               COALESCE((SELECT MAX(create_time) FROM member_sign_in_record WHERE user_id = u.id), u.create_time),
               COALESCE((SELECT MAX(create_time) FROM product_browse_history WHERE user_id = u.id), u.create_time)), update_time = update_time''')


def renumber():
    """单号都带时间，统一按记录时间重新编号，并同步到引用它们的地方。"""
    def number(table, prefix, column='no', extra=''):
        return f'''UPDATE {table} t JOIN (SELECT id, CONCAT('{prefix}', DATE_FORMAT(create_time, '%Y%m%d%H%i%s'),
            ROW_NUMBER() OVER (PARTITION BY create_time ORDER BY id)) AS fresh FROM {table}) n ON n.id = t.id SET t.{column} = n.fresh, t.update_time = t.update_time{extra}'''

    sql(';\n'.join([
        number('trade_order', 'o'), number('trade_after_sale', 'r'), number('pay_order_extension', 'P'), number('pay_refund', 'R'), number('pay_wallet_transaction', 'W'),
        'UPDATE trade_after_sale s JOIN trade_order o ON o.id = s.order_id SET s.order_no = o.no, s.update_time = s.update_time',
        "UPDATE pay_order p JOIN pay_order_extension e ON e.id = p.extension_id SET p.no = e.no, p.channel_order_no = CONCAT('MOCK-P-', e.no), p.update_time = p.update_time",
        "UPDATE pay_refund r JOIN pay_order p ON p.id = r.order_id SET r.order_no = p.no, r.channel_order_no = p.channel_order_no, r.channel_refund_no = CONCAT('MOCK-R-', r.no), r.update_time = r.update_time",
        '''UPDATE pay_order_extension e JOIN pay_order p ON p.extension_id = e.id SET e.channel_notify_data = JSON_OBJECT('status', 10, 'outTradeNo', e.no, 'channelOrderNo', p.channel_order_no,
            'successTime', UNIX_TIMESTAMP(p.success_time) * 1000), e.update_time = e.update_time WHERE p.success_time IS NOT NULL''',
        '''UPDATE pay_refund SET channel_notify_data = JSON_OBJECT('status', 10, 'outRefundNo', no, 'channelRefundNo', channel_refund_no, 'successTime', UNIX_TIMESTAMP(success_time) * 1000),
            update_time = update_time WHERE success_time IS NOT NULL''']))
    # 客服对话里的订单卡片带着旧单号
    for row in rows('SELECT id, conversation_id, content FROM promotion_kefu_message WHERE content_type = 11'):
        body = json.loads(row['content'])
        body['no'] = one('SELECT no FROM trade_order WHERE id = %s', body['id'])['no']
        fresh = json.dumps(body, ensure_ascii=False)
        sql('''UPDATE promotion_kefu_message SET content = %s, update_time = update_time WHERE id = %s;
               UPDATE promotion_kefu_conversation SET last_message_content = %s, update_time = update_time WHERE id = %s AND last_message_content = %s''',
            fresh, row['id'], fresh, row['conversation_id'], row['content'])


def write_statistics():
    """近 60 天的交易和商品统计。订单、退款、充值、佣金取自真实单据；浏览量按商品热度估算。"""
    first = shop.today - 60 * DAY
    days = 60 + (shop.begin.date() > shop.today)  # “今天”由后端实时计算；已经过完的，也要有一行

    def by_day(statement):
        return {row['day']: row for row in rows(statement)}

    created = by_day('SELECT DATE(create_time) AS day, COUNT(*) AS n FROM trade_order GROUP BY 1')
    paid = by_day('SELECT DATE(pay_time) AS day, COUNT(*) AS n, SUM(pay_price) AS price FROM trade_order WHERE pay_status = 1 GROUP BY 1')
    sales = by_day('SELECT DATE(refund_time) AS day, COUNT(*) AS n, SUM(refund_price) AS price FROM trade_after_sale WHERE refund_time IS NOT NULL GROUP BY 1')
    settled = by_day("SELECT DATE(unfreeze_time) AS day, SUM(price) AS price FROM trade_brokerage_record WHERE biz_type = '1' AND status = '1' GROUP BY 1")
    charged = by_day('SELECT DATE(pay_time) AS day, COUNT(*) AS n, SUM(pay_price) AS price FROM pay_wallet_recharge WHERE pay_status = 1 GROUP BY 1')
    returned = by_day('SELECT DATE(refund_time) AS day, COUNT(*) AS n, SUM(refund_pay_price) AS price FROM pay_wallet_recharge WHERE refund_time IS NOT NULL GROUP BY 1')

    def value(found, day, field):
        return int(found.get(str(day), {}).get(field) or 0)

    trade = []
    for offset in range(days):
        day = first + offset * DAY
        trade.append({'time': at(day, '00:00'), 'order_create_count': value(created, day, 'n'), 'order_pay_count': value(paid, day, 'n'), 'order_pay_price': value(paid, day, 'price'),
                      'after_sale_count': value(sales, day, 'n'), 'after_sale_refund_price': value(sales, day, 'price'), 'brokerage_settlement_price': value(settled, day, 'price'),
                      'wallet_pay_price': 0, 'recharge_pay_count': value(charged, day, 'n'), 'recharge_pay_price': value(charged, day, 'price'),
                      'recharge_refund_count': value(returned, day, 'n'), 'recharge_refund_price': value(returned, day, 'price'), 'create_time': min(at(day + DAY, '00:30'), shop.now)})
    insert('trade_statistics', trade)

    items = {(row['day'], row['spu_id']): row for row in rows('''SELECT DATE(i.create_time) AS day, i.spu_id, SUM(i.count) AS made, SUM(IF(o.pay_status = 1, i.count, 0)) AS paid,
        SUM(IF(o.pay_status = 1, i.pay_price, 0)) AS price, COUNT(DISTINCT i.user_id) AS people FROM trade_order_item i JOIN trade_order o ON o.id = i.order_id GROUP BY 1, 2''')}
    refunds = {(row['day'], row['spu_id']): row for row in rows('''SELECT DATE(create_time) AS day, spu_id, SUM(count) AS n, SUM(refund_price) AS price
        FROM trade_after_sale WHERE refund_time IS NOT NULL GROUP BY 1, 2''')}
    liked = {(row['day'], row['spu_id']): row['n'] for row in rows('SELECT DATE(create_time) AS day, spu_id, COUNT(DISTINCT user_id) AS n FROM product_favorite GROUP BY 1, 2')}
    carts = {(row['day'], row['spu_id']): row['n'] for row in rows('SELECT DATE(create_time) AS day, spu_id, COUNT(DISTINCT user_id) AS n FROM trade_cart GROUP BY 1, 2')}
    rng, records, seen = random.Random(60), [], collections.Counter()
    for offset in range(days):
        day = first + offset * DAY
        busy = (1 if lib.is_workday(day) else .55) * (.7 + offset / 100)
        for spu in D.SPUS:
            spu_id = GOODS[spu['key']]['spu_id']
            row, back = items.get((str(day), spu_id), {}), refunds.get((str(day), spu_id), {})
            paid_count = int(row.get('paid') or 0)
            views = int((spu['hot'] * 2.6 + (0 if spu.get('status') else 2)) * busy * rng.uniform(.6, 1.5)) + int(row.get('people') or 0) * 6 + paid_count
            visitors = max(int(views * rng.uniform(.5, .72)), paid_count, 1 if views else 0)
            seen[spu_id] += views
            records.append({
                'time': day, 'spu_id': spu_id, 'browse_count': views, 'browse_user_count': visitors, 'favorite_count': liked.get((str(day), spu_id), 0) + (rng.random() < spu['hot'] / 25),
                'cart_count': max(carts.get((str(day), spu_id), 0), int(row.get('people') or 0)) + (rng.random() < spu['hot'] / 12), 'order_count': int(row.get('made') or 0), 'order_pay_count': paid_count,
                'order_pay_price': int(row.get('price') or 0), 'after_sale_count': int(back.get('n') or 0), 'after_sale_refund_price': int(back.get('price') or 0),
                'browse_convert_percent': 100 * paid_count // visitors if visitors else 0, 'create_time': min(at(day + DAY, '00:30'), shop.now)})
    insert('product_statistics', records)
    today_views = {row['spu_id']: row['n'] for row in rows('SELECT spu_id, COUNT(*) AS n FROM product_browse_history WHERE create_time >= %s GROUP BY 1', at(shop.today, '00:00'))}
    sql(';'.join(f'UPDATE product_spu SET browse_count = {seen[g["spu_id"]] + 5 * today_views.get(g["spu_id"], 0)}, update_time = update_time WHERE id = {g["spu_id"]}' for g in GOODS.values()))
    log(f'统计：交易 {len(trade)} 天，商品 {len(records)} 行')


# ========== 公众号 ==========

def write_mp():
    """公众号只有一个演示账号，没有真实凭证：账号和自动回复走接口，其余要向微信同步的直接写表。"""
    account = api(ADMIN, 'POST', '/mp/account/create', {
        **D.MP_ACCOUNT, 'appId': 'wx-demo-not-configured', 'appSecret': '未配置', 'token': 'demo', 'aesKey': '', 'qrCodeUrl': ''})
    for kind, keyword, match, received_type, reply in D.MP_REPLIES:
        api(ADMIN, 'POST', '/mp/auto-reply/create', {'accountId': account, 'type': kind, 'requestKeyword': keyword, 'requestMatch': match, 'requestMessageType': received_type,
                                                     'responseMessageType': 'text', 'responseContent': reply})
    stamp(when(-58, '11:20'))
    base = {'account_id': account, 'app_id': 'wx-demo-not-configured'}
    rng, created = random.Random(8), when(-58, '14:00')

    tags = insert('mp_tag', [{**base, 'tag_id': 100 + number, 'name': name, 'count': count, 'create_time': created} for number, (name, count) in enumerate(D.MP_TAGS, 1)])
    picked = collections.defaultdict(list)
    for number, (_, count) in enumerate(D.MP_TAGS, 1):
        for name in rng.sample(D.MP_USERS, count):
            picked[name].append(100 + number)
    by_name = {m['nickname']: m for m in D.members()}
    fans = []
    for number, name in enumerate(D.MP_USERS, 1):
        member = by_name[name]
        joined = when(member['day'], '12:00') + number * MINUTE
        left = name in ('青梧', '贺新')
        fans.append({**base, 'openid': f'demo-openid-{number:04d}', 'subscribe_status': 1 if left else 0, 'subscribe_time': joined, 'unsubscribe_time': joined + 21 * DAY if left else None,
                     'nickname': name, 'head_image_url': shop.pic[f'avatar-{MEMBERS[member["tail"]]["id"] % len(D.AVATARS)}'], 'language': 'zh_CN', 'remark': D.MP_REMARKS.get(name, ''),
                     'tag_ids': ','.join(map(str, picked[name])), 'create_time': joined})
    fan = dict(zip(D.MP_USERS, insert('mp_user', fans)))

    def menu(name, kind, content, parent, moment):
        view = kind == 'view'
        return insert('mp_menu', {**base, 'name': name, 'menu_key': content if kind == 'click' else None, 'parent_id': parent, 'type': kind or None, 'url': 'https://mall.example.com' + content if view else None,
                                  'reply_message_type': 'text' if kind == 'click' else None, 'reply_content': D.MP_MENU_REPLIES.get(content), 'create_time': moment})[0]

    menus = 0
    for top in D.MP_MENUS:
        if isinstance(top[2], str):
            menus += bool(menu(*top, 0, created))
            continue
        parent = menu(top[0], '', None, 0, created)
        menus += 1 + len([menu(*child, parent, created) for child in top[2]])

    talks = []
    for name, day, clock, lines in D.MP_DIALOGS:
        moment = when(day, clock)
        for number, (who, kind, content) in enumerate(lines):
            event, _, key = content.partition(':') if kind == 'event' else ('', '', '')
            talks.append({**base, 'msg_id': 24000000000 + len(talks) * 137 if who == 'u' and kind != 'event' else None, 'user_id': fan[name], 'openid': f'demo-openid-{D.MP_USERS.index(name) + 1:04d}',
                          'type': kind, 'send_from': 1 if who == 'u' else 2, 'content': content if kind == 'text' else None, 'event': event or None, 'event_key': key or None,
                          'create_time': min(moment + number * dt.timedelta(seconds=75), shop.now)})
    insert('mp_message', talks)
    insert('mp_material', [{**base, 'media_id': f'demo-media-{number:03d}', 'type': kind, 'permanent': int(kept), 'url': shop.pic[f'banner-{key}'] if key else '', 'name': name, 'title': title or None,
                            'introduction': intro or None, 'create_time': when(-50 + 4 * number, '10:30')} for number, (kind, name, kept, key, title, intro) in enumerate(D.MP_MATERIALS, 1)])
    insert('mp_message_template', [{**base, 'template_id': f'demo-template-{number:02d}', 'title': title, 'content': content, 'example': example, 'primary_industry': '消费品', 'deputy_industry': '消费品',
                                    'create_time': created} for number, (title, content, example) in enumerate(D.MP_TEMPLATES, 1)])
    log(f'公众号：标签 {len(tags)}，粉丝 {len(fans)}，菜单 {menus}，消息 {len(talks)}，素材 {len(D.MP_MATERIALS)}，自动回复 {len(D.MP_REPLIES)}')


# ========== 检查 ==========

def verify_all(tables):
    """写完之后核对：没有未来的记录，金额对得上，每种状态都有数据。"""
    late = {table: row['n'] for table in tables if (row := one(f"SELECT COUNT(*) AS n FROM `{table}` WHERE create_time > %s", shop.now + MINUTE))['n']}
    check(not late, f'有晚于现在的记录：{late}')
    wrong = one('''SELECT COUNT(*) AS n FROM trade_order o JOIN (SELECT order_id, SUM(pay_price) AS pay, SUM(count) AS n FROM trade_order_item GROUP BY order_id) i ON i.order_id = o.id
        WHERE o.pay_price <> i.pay OR o.product_count <> i.n''')['n']
    check(not wrong, f'{wrong} 笔订单与明细的金额对不上')
    wrong = one('''SELECT COUNT(*) AS n FROM trade_order o JOIN pay_order p ON p.id = o.pay_order_id WHERE o.pay_price <> p.price OR (o.pay_status = 1) <> (p.status IN (10, 20))''')['n']
    check(not wrong, f'{wrong} 笔订单与支付单对不上')
    wrong = one('SELECT COUNT(*) AS n FROM member_user WHERE point < 0 OR experience < 0')['n'] + one('SELECT COUNT(*) AS n FROM product_sku WHERE stock < 0')['n']
    check(not wrong, '出现了负的积分、经验或库存')
    for title, table, column, wanted in (
            ('订单状态', 'trade_order', 'status', (0, 10, 20, 30, 40)), ('订单类型', 'trade_order', 'type', (0, 1, 2, 3, 4)), ('售后状态', 'trade_after_sale', 'status', (10, 20, 30, 40, 50, 61, 62, 63)),
            ('商品状态', 'product_spu', 'status', (-1, 0, 1)), ('优惠券状态', 'promotion_coupon', 'status', (1, 2, 3)), ('提现状态', 'trade_brokerage_withdraw', 'status', (0, 11, 20)),
            ('支付单状态', 'pay_order', 'status', (0, 10, 20, 30)), ('转账状态', 'pay_transfer', 'status', (5, 10, 20)), ('通知状态', 'pay_notify_task', 'status', (10, 20, 21, 22)),
            ('拼团状态', 'promotion_combination_record', 'status', (0, 1, 2)), ('砍价状态', 'promotion_bargain_record', 'status', (1, 2, 3)), ('佣金状态', 'trade_brokerage_record', 'status', (0, 1, 2))):
        found = {int(row['v']): row['n'] for row in rows(f'SELECT {column} AS v, COUNT(*) AS n FROM {table} WHERE deleted = 0 GROUP BY 1 ORDER BY 1')}
        check(set(wanted) <= set(found), f'{title}缺少：{sorted(set(wanted) - set(found))}')
        log(f'  {title}：' + '，'.join(f'{key}={count}' for key, count in found.items()))


def leave():
    """退出会员登录，删掉这些登录留下的令牌和验证码。"""
    tokens = tuple(member['token'] for member in MEMBERS.values() if member.get('token'))
    for member in MEMBERS.values():
        if member.get('token'):
            send('POST', '/member/auth/logout', {}, member['token'])
    if tokens:
        sql('DELETE r FROM system_oauth2_refresh_token r JOIN system_oauth2_access_token a ON a.refresh_token = r.refresh_token WHERE a.access_token IN %s', tokens)
        sql('DELETE FROM system_oauth2_access_token WHERE access_token IN %s', tokens)
    sql("DELETE FROM system_sms_code WHERE mobile LIKE '19900006%'")


def run(ctx):
    begin = dt.datetime.now().replace(microsecond=0)
    shop.begin = begin
    shop.today = ctx.today if begin >= at(ctx.today, '09:00') else ctx.today - DAY  # 一大早还没开门，故事停在昨晚
    shop.now = min(begin - 4 * MINUTE, at(shop.today, '23:50'))  # 演示数据里的“现在”
    shop.queue, shop.order, shop.skipped, shop.ends = [], itertools.count(), [], []
    shop.rng, shop.free_from = random.Random(20260), 9900
    shop.comments = {key: list(values) for key, values in D.COMMENTS.items()}
    tables = [row['name'] for row in rows('''SELECT table_name AS name FROM information_schema.tables WHERE table_schema = %s
        AND table_name REGEXP '^(product|promotion|trade|member|pay|mp)_' ORDER BY table_name''', lib.DB['name'])]
    clean(tables)
    prepare_stamp(tables)
    pictures()
    setup_shop()
    stamp(when(-68, '10:00'))
    setup_goods()
    stamp(when(-66, '15:00'))
    setup_promotions()
    stamp(when(-65, '11:00'))
    setup_content()
    plan_people()
    plan_orders()
    plan_rest()
    try:
        log(f'重演 60 天：先安排了 {len(shop.queue)} 件事')
        log(f'重演完成，共 {replay()} 步')
        write_transfers()
        finish_shop()
        write_statistics()
        write_mp()
        time.sleep(1)  # 等最后几条异步写入
        stamp(shop.now)
    finally:
        leave()
    for line in shop.skipped:
        log('  跳过', line)
    verify_all(tables)
    names = {'member_user': '会员', 'product_spu': '商品', 'trade_order': '订单', 'trade_after_sale': '售后', 'product_comment': '评价', 'promotion_coupon': '优惠券',
             'pay_order': '支付单', 'pay_wallet': '钱包', 'member_sign_in_record': '签到', 'promotion_kefu_message': '客服消息', 'mp_message': '公众号消息'}
    log('写入：' + '，'.join(f'{title} {one(f"SELECT COUNT(*) AS n FROM {table} WHERE deleted = 0")["n"]}' for table, title in names.items()))
