"""物联网演示数据：公司办公区、机房、样品仓和两个客户现场的设备。

- 分类、产品、物模型、设备、场景规则、固件都走接口，按产品标识、设备名称识别，已存在的沿用。
- 历史属性走模块自己的离线补传通道：往消息总线（Redis Stream）投递带 spoolTime 的消息，由后端消费、入时序库。
  每台设备只补最后一条日志之后的时段，所以重跑只会接着往后写。
- 下行指令没有真实网关在线，历史记录直接写时序库；连不上 Redis 或时序库时跳过对应部分，其余照常。
"""
import datetime as dt
import hashlib
import json
import math
import os
import socket
import time
import urllib.parse
import urllib.request

import lib

ENABLED, DISABLED = 0, 1
ONLINE, OFFLINE = 1, 2
DIRECT, CHILD, GATEWAY = 0, 1, 2  # 直连、网关子设备、网关
WIFI, ETHERNET, OTHER = 0, 2, 3
HISTORY_DAYS = 11  # 第一次执行时补几天的历史，要盖住下面最早的告警
STREAM = 'iot_device_message'  # 后端消费上行消息的 Stream
POST, EVENT, STATE, SET, INVOKE = 'thing.property.post', 'thing.event.post', 'thing.state.update', 'thing.property.set', 'thing.service.invoke'

CATEGORIES = [  # 名称, 状态, 说明
    ('环境感知', ENABLED, '温湿度、空气质量、漏水和人体存在'), ('边缘网关', ENABLED, '现场汇聚与协议转换'), ('空间显示', ENABLED, '会议室门牌、工位牌'),
    ('能源计量', ENABLED, '插座、电表'), ('照明控制', ENABLED, '灯控面板，研发中'), ('安防监测', DISABLED, '暂未立项'),
]


# ---------- 物模型 ----------

def number(kind, low, high, step, unit='', label=''):
    return {'dataType': kind, 'dataSpecs': {'dataType': kind, 'min': str(low), 'max': str(high), 'step': str(step), 'unit': unit, 'unitName': label}}


def text(length):
    return {'dataType': 'text', 'dataSpecs': {'dataType': 'text', 'length': length}}


def choice(kind, *names):
    return {'dataType': kind, 'dataSpecsList': [{'dataType': kind, 'name': name, 'value': value} for value, name in enumerate(names)]}


def struct(**fields):
    return {'dataType': 'struct', 'dataSpecsList': [
        {'dataType': 'struct', 'identifier': key, 'name': name, 'accessMode': 'r', 'required': True, 'childDataType': spec['dataType'],
         **{part: spec[part] for part in ('dataSpecs', 'dataSpecsList') if part in spec}} for key, (name, spec) in fields.items()]}


def prop(identifier, name, spec, access='r', description=None):
    return {'type': 1, 'identifier': identifier, 'name': name, 'description': description, 'property': {'identifier': identifier, 'name': name, 'accessMode': access, 'required': True, **spec}}


def params(direction, items):
    return [{'identifier': key, 'name': name, 'direction': direction, 'paraOrder': order, **spec} for order, (key, name, spec) in enumerate(items)]


def service(identifier, name, inputs=(), outputs=(), call='async', description=None):
    return {'type': 2, 'identifier': identifier, 'name': name, 'description': description, 'service': {
        'identifier': identifier, 'name': name, 'required': False, 'callType': call, 'method': INVOKE, 'inputParams': params('input', inputs), 'outputParams': params('output', outputs)}}


def event(identifier, name, kind, outputs=(), description=None):
    return {'type': 3, 'identifier': identifier, 'name': name, 'description': description, 'event': {
        'identifier': identifier, 'name': name, 'required': False, 'type': kind, 'method': EVENT, 'outputParams': params('output', outputs)}}


CELSIUS = number('float', -40, 80, 0.1, '°C', '摄氏度')
HUMIDITY = number('float', 0, 100, 0.1, '%RH', '相对湿度')
PERCENT = number('int', 0, 100, 1, '%', '百分比')
LUX = number('int', 0, 65535, 1, 'Lux', '照度')
AMPERE = number('float', 0, 200, 0.01, 'A', '安培')
KWH = number('double', 0, 9999999, 0.01, 'kW·h', '千瓦时')
BATTERY = prop('battery', '剩余电量', PERCENT)
SIGNAL = prop('rssi', '信号强度', number('int', -120, 0, 1, 'dBm', '分贝毫瓦'))

PRODUCTS = {  # 键: (名称, 产品标识, 分类, 设备类型, 联网方式, 协议, 动态注册, 说明, 物模型)
    'GW': ('GW-200 边缘网关', 'GW200R7KQ2MXVB4N', '边缘网关', GATEWAY, ETHERNET, 'mqtt', True, '双网口，最多接入 64 个子设备，断网时本地暂存 7 天', [
        prop('cpuUsage', '处理器使用率', number('float', 0, 100, 0.1, '%', '百分比')), prop('memoryUsage', '内存使用率', number('float', 0, 100, 0.1, '%', '百分比')),
        prop('onlineChildren', '在线子设备数', number('int', 0, 64, 1)), prop('uptime', '连续运行时长', number('int', 0, 100000, 1, 'h', '小时')),
        prop('network', '网络信息', struct(ip=('地址', text(32)), mode=('接入方式', choice('enum', '主网口', '备用网口')))),
        prop('uploadInterval', '上传间隔', number('int', 10, 3600, 10, 's', '秒'), 'rw'),
        service('reboot', '重启', description='约 40 秒后恢复在线'), service('syncChildren', '同步子设备', outputs=[('count', '子设备数', number('int', 0, 64, 1))], call='sync'),
        event('networkSwitch', '网络切换', 'info', [('mode', '切换到', choice('enum', '主网口', '备用网口'))])]),
    'TH': ('TH-100 温湿度传感器', 'TH100P5CZ8WJDE3H', '环境感知', CHILD, OTHER, 'mqtt', False, '电池供电，默认每 10 分钟上报一次', [
        prop('temperature', '温度', CELSIUS), prop('humidity', '湿度', HUMIDITY), BATTERY, SIGNAL,
        prop('reportInterval', '上报周期', number('int', 60, 3600, 60, 's', '秒'), 'rw'),
        service('calibrate', '校准', [('offset', '温度修正值', number('float', -5, 5, 0.1, '°C', '摄氏度'))], description='下一次上报时生效'),
        event('batteryLow', '电量不足', 'alert', [('battery', '剩余电量', PERCENT)])]),
    'AQ': ('AQ-150 空气质量监测仪', 'AQ150T9FY6LNGS2C', '环境感知', DIRECT, WIFI, 'mqtt', True, '壁挂安装，五合一传感', [
        prop('co2', '二氧化碳', number('int', 400, 5000, 1, 'ppm', '百万分率')), prop('pm25', '细颗粒物', number('int', 0, 500, 1, 'μg/m³', '微克每立方米')),
        prop('tvoc', '挥发性有机物', number('float', 0, 10, 0.01, 'mg/m³', '毫克每立方米')), prop('temperature', '温度', CELSIUS), prop('humidity', '湿度', HUMIDITY), prop('illuminance', '照度', LUX),
        event('airPoor', '空气质量偏差', 'alert', [('co2', '二氧化碳', number('int', 400, 5000, 1, 'ppm', '百万分率'))])]),
    'LK': ('LK-220 漏水检测器', 'LK220D4HU7RQKA9T', '环境感知', CHILD, OTHER, 'mqtt', False, '检测绳长 5 米，可续接', [
        prop('leakState', '漏水状态', choice('bool', '正常', '漏水')), BATTERY, SIGNAL,
        event('leak', '检测到漏水', 'error', [('position', '位置', number('int', 0, 50, 1, 'm', '米'))])]),
    'PS': ('PS-90 人体存在传感器', 'PS90XE3VN8BMYW6J', '环境感知', CHILD, OTHER, 'mqtt', False, '吸顶安装，静坐可识别', [
        prop('occupied', '是否有人', choice('bool', '无人', '有人')), prop('illuminance', '照度', LUX), BATTERY]),
    'DP': ('DP-300 会议室门牌', 'DP300C2GT5PSFZ8K', '空间显示', DIRECT, WIFI, 'mqtt', True, '4.2 英寸电子纸屏，日程变化时刷新', [
        prop('screenState', '屏幕状态', choice('enum', '休眠', '显示中', '刷新中')), prop('meeting', '当前会议', text(64)), prop('refreshCount', '累计刷新次数', number('int', 0, 1000000, 1, 'count', '次')), BATTERY,
        service('refresh', '刷新屏幕', [('title', '标题', text(32)), ('period', '时段', text(32))]), event('refreshFailed', '刷新失败', 'error', [('reason', '原因', text(64))])]),
    'SP': ('SP-400 智能插座', 'SP400J8NW3XKHR5Q', '能源计量', DIRECT, WIFI, 'mqtt', True, '额定 10A，带电量计量', [
        prop('power', '开关', choice('bool', '关', '开'), 'rw'), prop('load', '有功功率', number('float', 0, 2500, 0.1, 'W', '瓦特')), prop('current', '电流', AMPERE), prop('energy', '累计用电量', KWH),
        service('cutoff', '保护断电', description='断电后需要现场复位'), event('overload', '过载', 'alert', [('current', '电流', AMPERE)])]),
    'PM': ('PM-600 三相电表', 'PM600B6MC9DVLU2G', '能源计量', DIRECT, ETHERNET, 'modbus_tcp_client', False, '平台按寄存器轮询，不需要网关', [
        prop('voltage', '平均相电压', number('float', 0, 500, 0.1, 'V', '伏特')), prop('current', '平均电流', AMPERE), prop('activePower', '有功功率', number('float', 0, 200, 0.01, 'kW', '千瓦')),
        prop('powerFactor', '功率因数', number('float', 0, 1, 0.01)), prop('energy', '正向有功电量', KWH)]),
    'LC': ('LC-700 灯控面板', 'LC700A3SZ6EJTP8Y', '照明控制', DIRECT, WIFI, 'mqtt', False, '四路开关加情景键，物模型还在讨论', [
        prop('channel1', '一路开关', choice('bool', '关', '开'), 'rw'), prop('brightness', '亮度', PERCENT, 'rw'), prop('scene', '情景', choice('enum', '办公', '投影', '离开'), 'rw')]),
}

GROUPS = [('总部办公区', '3 楼、4 楼的开放办公区和会议室'), ('机房与弱电间', '重点保障，告警发给运维'), ('样品仓', '1 楼样品与备件仓库'), ('客户现场', '试点项目，只看运行状态'), ('待安装', '已登记，还没有上电')]

HQ, WEST = (30.2866, 120.0713), (30.2519, 120.2107)  # 总部、客户现场的大致坐标
DEVICES = [  # 名称, 备注名, 产品, 网关, 分组, 坐标, 最后状态（on 在线 off 离线 new 未激活）
    ('GW200_HQ_3F', '3 楼弱电间网关', 'GW', None, '机房与弱电间', HQ, 'on'), ('GW200_HQ_4F', '4 楼弱电间网关', 'GW', None, '机房与弱电间', HQ, 'on'),
    ('GW200_WH_01', '样品仓网关', 'GW', None, '样品仓', HQ, 'on'), ('GW200_TL_01', '棠梨会议中心网关', 'GW', None, '客户现场', WEST, 'on'),
    ('GW200_YS_01', '远山冷链 B 区网关', 'GW', None, '客户现场', WEST, 'off'),
    ('TH100_ROOM_A', '机房 A 列机柜', 'TH', 'GW200_HQ_3F', '机房与弱电间', HQ, 'on'), ('TH100_ROOM_B', '机房 B 列机柜', 'TH', 'GW200_HQ_3F', '机房与弱电间', HQ, 'on'),
    ('TH100_HQ_3F', '3 楼开放办公区', 'TH', 'GW200_HQ_3F', '总部办公区', HQ, 'on'), ('TH100_HQ_403', '403 培训室', 'TH', 'GW200_HQ_4F', '总部办公区', HQ, 'on'),
    ('TH100_WH_01', '样品仓货架区', 'TH', 'GW200_WH_01', '样品仓', HQ, 'on'), ('TH100_WH_02', '样品仓防潮柜', 'TH', 'GW200_WH_01', '样品仓', HQ, 'on'),
    ('TH100_TL_01', '棠梨主会场', 'TH', 'GW200_TL_01', '客户现场', WEST, 'on'), ('TH100_YS_01', '远山冷链 1 号库', 'TH', 'GW200_YS_01', '客户现场', WEST, 'off'),
    ('TH100_YS_02', '远山冷链 2 号库', 'TH', 'GW200_YS_01', '客户现场', WEST, 'off'),
    ('AQ150_HQ_301', '301 会议室', 'AQ', None, '总部办公区', HQ, 'on'), ('AQ150_HQ_3F', '3 楼开放办公区', 'AQ', None, '总部办公区', HQ, 'on'), ('AQ150_HQ_403', '403 培训室', 'AQ', None, '总部办公区', HQ, 'on'),
    ('LK220_ROOM', '机房空调下方', 'LK', 'GW200_HQ_3F', '机房与弱电间', HQ, 'on'), ('LK220_PANTRY', '3 楼茶水间水槽下', 'LK', 'GW200_HQ_3F', '总部办公区', HQ, 'on'),
    ('PS90_HQ_301', '301 会议室', 'PS', 'GW200_HQ_3F', '总部办公区', HQ, 'on'), ('PS90_HQ_302', '302 会议室', 'PS', 'GW200_HQ_3F', '总部办公区', HQ, 'on'), ('PS90_HQ_403', '403 培训室', 'PS', 'GW200_HQ_4F', '总部办公区', HQ, 'on'),
    ('DP300_HQ_301', '301 会议室门牌', 'DP', None, '总部办公区', HQ, 'on'), ('DP300_HQ_302', '302 会议室门牌', 'DP', None, '总部办公区', HQ, 'on'), ('DP300_HQ_403', '403 培训室门牌', 'DP', None, '总部办公区', HQ, 'on'),
    ('SP400_HQ_301', '301 投影插座', 'SP', None, '总部办公区', HQ, 'on'), ('SP400_HQ_PANTRY', '茶水间饮水机', 'SP', None, '总部办公区', HQ, 'on'), ('SP400_HQ_SIGN', '前台灯箱', 'SP', None, '总部办公区', HQ, 'on'),
    ('SP400_HQ_PRINT', '4 楼打印机', 'SP', None, '总部办公区', HQ, 'off'),
    ('PM600_HQ_3F', '3 楼总配电', 'PM', None, '机房与弱电间', HQ, 'on'), ('PM600_ROOM', '机房配电', 'PM', None, '机房与弱电间', HQ, 'on'),
    ('TH100_NEW_01', '备用传感器', 'TH', None, '待安装', None, 'new'), ('TH100_NEW_02', '备用传感器', 'TH', None, '待安装', None, 'new'), ('DP300_NEW_01', '302 门牌备件', 'DP', None, '待安装', None, 'new'),
]
QUIET = {'GW200_YS_01': (-1, '03:20'), 'TH100_YS_01': (-1, '03:20'), 'TH100_YS_02': (-1, '03:20'), 'SP400_HQ_PRINT': (-2, '18:40')}  # 离线设备最后一次上报

MEETINGS = ['产品周会', '制造数据看板评审', '客户方案沟通', '迭代计划会', '供应商到访', '月度经营例会', '招聘面试', '培训：设备接入']


def clock(moment):
    return moment.hour + moment.minute / 60


def busy(moment):
    """工作时间为 1，午休 0.4，晚上和周末 0。"""
    if not lib.is_workday(moment.date()):
        return 0
    hour = clock(moment)
    return 1 if 9 <= hour < 12 or 13.5 <= hour < 18.3 else 0.4 if 12 <= hour < 13.5 else 0


class Telemetry:
    """按设备和时刻推算属性。同一设备同一时刻永远算出同样的值。"""

    def __init__(self, kit):
        self.kit = kit
        self.start = lib.at(lib.day(-HISTORY_DAYS), '00:00')
        # 有告警记录的几个时段：设备 → [(起, 止, 属性, 起始值, 结束值)]
        self.peaks = {
            'TH100_ROOM_A': [(kit.when(-6, '14:00'), kit.when(-6, '16:30'), 'temperature', 28.4, 30.1)], 'TH100_ROOM_B': [(kit.when(-6, '14:00'), kit.when(-6, '16:30'), 'temperature', 27.6, 28.9)],
            'TH100_WH_01': [(kit.when(-4, '19:00'), kit.when(-4, '23:00'), 'humidity', 71.5, 76.8), (kit.when(0, '05:00'), kit.when(0, '08:30'), 'humidity', 70.6, 72.9)],
            'TH100_YS_01': [(kit.when(-5, '02:00'), kit.when(-5, '04:30'), 'temperature', -13.6, -11.9)], 'TH100_YS_02': [(self.start, kit.when(-5, '10:30'), 'battery', 17, 14)],
            'LK220_PANTRY': [(kit.when(-3, '08:00'), kit.when(-3, '09:00'), 'leakState', 1, 1)],
        }

    def read(self, name, kind, moment):
        dice = self.kit.dice(f'iot-{name}-{moment:%Y%m%d%H%M}')
        fixed = self.kit.dice(f'iot-{name}')  # 设备自己的固定偏差
        shift, days, work, hour = fixed.uniform(-0.6, 0.6), (moment - self.start).total_seconds() / 86400, busy(moment), clock(moment)
        wave = math.sin((hour - 9) / 24 * 2 * math.pi)
        noise = lambda spread: dice.uniform(-spread, spread)
        battery = {'TH100_WH_02': 14, 'PS90_HQ_302': 31}.get(name, 78 + fixed.randrange(18)) - int(days / 5)
        if kind == 'TH':
            base = -18.2 if '_YS_' in name else 23.0 if '_ROOM_' in name else 19.5 if '_WH_' in name else 21.8
            swing = 0.4 if '_ROOM_' in name or '_YS_' in name else 1.1
            damp = 38 if name == 'TH100_WH_02' else 62 if '_YS_' in name else 55
            values = {'temperature': round(base + shift + swing * wave + (1.2 * work if '_HQ_' in name else 0) + noise(0.25), 1), 'humidity': round(damp + shift * 4 - 3 * wave + noise(1.5), 1),
                      'battery': battery, 'rssi': -58 - fixed.randrange(20) + dice.randrange(-3, 4), 'reportInterval': 600}
        elif kind == 'AQ':
            crowd = {'AQ150_HQ_301': 620, 'AQ150_HQ_3F': 330, 'AQ150_HQ_403': 450}[name]
            meeting = work if name == 'AQ150_HQ_3F' else work * dice.choice([0.15, 0.6, 1.0])
            values = {'co2': int(432 + crowd * meeting + noise(28)), 'pm25': int(17 + 5 * wave + noise(5)), 'tvoc': round(0.16 + 0.18 * meeting + abs(noise(0.04)), 2), 'temperature': round(21.6 + shift + 1.4 * meeting + 0.6 * wave + noise(0.2), 1),
                      'humidity': round(48 - 3 * wave + noise(1.6), 1), 'illuminance': int(max(3, 380 * work + 160 * max(0, math.sin((hour - 6) / 12 * math.pi)) + noise(20)))}
        elif kind == 'LK':
            values = {'leakState': 0, 'battery': battery, 'rssi': -66 + dice.randrange(-3, 4)}
        elif kind == 'PS':
            values = {'occupied': 1 if dice.random() < 0.7 * work else 0, 'illuminance': int(max(2, 420 * work + noise(30))), 'battery': battery}
        elif kind == 'DP':
            values = {'screenState': 1 if work else 0, 'meeting': dice.choice(MEETINGS) if work == 1 and dice.random() < 0.65 else '空闲', 'refreshCount': int(1200 + fixed.randrange(900) + days * 14), 'battery': battery}
        elif kind == 'SP':
            load = {'SP400_HQ_301': 215 * (work == 1 and dice.random() < 0.6) + 1.3, 'SP400_HQ_PANTRY': dice.choice([28, 34, 410]) if 8 <= hour < 20 else 27,
                    'SP400_HQ_SIGN': 62 if 17.5 <= hour < 22 else 0.6, 'SP400_HQ_PRINT': dice.choice([9, 9, 260]) if work else 7.5}[name]
            daily = {'SP400_HQ_301': 1.1, 'SP400_HQ_PANTRY': 2.6, 'SP400_HQ_SIGN': 0.3, 'SP400_HQ_PRINT': 0.7}[name]
            values = {'power': 1, 'load': round(load + abs(noise(0.8)), 1), 'current': round(load / 221, 2), 'energy': round(80 + fixed.randrange(60) + daily * days, 2)}
        elif kind == 'PM':
            amps = (9 + 21 * work + noise(1.2)) if name == 'PM600_HQ_3F' else 14 + 1.5 * wave + noise(0.5)
            volts, factor = 221 + noise(1.8), round(0.94 + noise(0.02), 2)
            daily = 148 if name == 'PM600_HQ_3F' else 212
            values = {'voltage': round(volts, 1), 'current': round(amps, 2), 'activePower': round(volts * amps * 3 * factor / 1000, 2), 'powerFactor': factor, 'energy': round(21800 + fixed.randrange(4000) + daily * days, 2)}
        else:
            values = {'cpuUsage': round(16 + 9 * work + noise(4), 1), 'memoryUsage': round(46 + shift * 5 + noise(2), 1), 'onlineChildren': sum(1 for row in DEVICES if row[3] == name), 'uptime': int(300 + fixed.randrange(400) + days * 24),
                      'network': {'ip': f'192.168.{10 + fixed.randrange(6)}.{20 + fixed.randrange(80)}', 'mode': 0}, 'uploadInterval': 60}
        for begin, end, field, first, last in self.peaks.get(name, ()):
            if begin <= moment <= end:
                part = (moment - begin).total_seconds() / (end - begin).total_seconds()
                value = first + (last - first) * math.sin(part * math.pi / 2)
                values[field] = int(round(value)) if isinstance(first, int) else round(value + noise(0.1), 1)
        return values

    @staticmethod
    def step(kind):
        """多少分钟上报一次。真实设备更密，演示取一小时，页面上的曲线已经连续。"""
        return 120 if kind in ('PS', 'DP', 'LK') else 60

    def slots(self, name, kind, until):
        """这台设备的上报时刻。每台错开几分钟。"""
        moment = self.start + dt.timedelta(minutes=self.kit.dice(f'iot-slot-{name}').randrange(0, 9))
        while moment <= until:
            yield moment
            moment += dt.timedelta(minutes=self.step(kind))


# ---------- 外部连接 ----------

class Redis:
    """只实现需要的命令。端口优先读 REDIS_PORT，没有时问后端连的是哪个端口。"""

    def __init__(self):
        port = os.environ.get('REDIS_PORT') or lib.api('admin', 'GET', '/infra/redis/get-monitor-info')['info'].get('tcp_port', 6379)
        self.link = socket.create_connection((os.environ.get('REDIS_HOST', '127.0.0.1'), int(port)), timeout=20)
        self.file = self.link.makefile('rb')
        if os.environ.get('REDIS_PASSWORD'):
            self.call('AUTH', os.environ['REDIS_PASSWORD'])

    def send(self, *parts):
        parts = [part if isinstance(part, bytes) else str(part).encode() for part in parts]
        self.link.sendall(b'*%d\r\n' % len(parts) + b''.join(b'$%d\r\n%s\r\n' % (len(part), part) for part in parts))

    def reply(self):
        line = self.file.readline().rstrip(b'\r\n')
        kind, body = line[:1], line[1:]
        if kind == b'-':
            raise RuntimeError('Redis：' + body.decode())
        if kind == b':':
            return int(body)
        if kind == b'$':
            return None if body == b'-1' else self.file.read(int(body) + 2)[:-2].decode()
        if kind == b'*':
            return None if body == b'-1' else [self.reply() for _ in range(int(body))]
        return body.decode()

    def call(self, *parts):
        self.send(*parts)
        return self.reply()

    def lag(self):
        """各消费组还没处理完的消息数，取最大的一组。"""
        groups = [dict(zip(group[::2], group[1::2])) for group in self.call('XINFO', 'GROUPS', STREAM)]
        return max([(group.get('lag') or 0) + (group.get('pending') or 0) for group in groups] or [0])


def questdb(query):
    """时序库的 HTTP 接口。端口由 QUESTDB_HTTP 指定，或由 QUESTDB_PORT 推算（官方默认 8812 对应 9000）。"""
    base = os.environ.get('QUESTDB_HTTP') or f'http://127.0.0.1:{int(os.environ.get("QUESTDB_PORT", 8812)) + 188}'
    with urllib.request.urlopen(f'{base}/exec?{urllib.parse.urlencode({"query": query})}', timeout=30) as reply:
        return json.loads(reply.read())


# ---------- 写入 ----------

def message_id(device, moment, tail):
    """消息编号：同一台设备、同一时刻、同一类消息永远算出同一个，重跑不会重复。"""
    return hashlib.md5(f'worktocompany-{device}-{moment:%Y%m%d%H%M}-{tail}'.encode()).hexdigest()


class Site:
    def __init__(self, kit):
        self.kit, self.when = kit, kit.when
        self.telemetry = Telemetry(kit)
        self.made = kit.when(-40, '10:00')
        self.dated = []  # (表, 编号, 时间, 创建人)：接口建出来的记录，最后统一改到过去

    def ensure(self, table, key, url, moment, by='mengqiu', **body):
        """按 key 找，没有就用接口建一个，返回编号。"""
        field, value = key
        found = lib.one(f'SELECT id FROM {table} WHERE `{field}` = %s AND deleted = 0', value)
        number = found['id'] if found else lib.api('admin', 'POST', url, body)
        self.dated.append((table, number, moment, by))
        return number

    def master(self):
        later = lambda count: self.made + dt.timedelta(minutes=count)
        self.categories = {name: self.ensure('iot_product_category', ('name', name), '/iot/product-category/create', later(index), name=name, sort=index + 1, status=status, description=text)
                           for index, (name, status, text) in enumerate(CATEGORIES)}
        self.products, self.models = {}, {}
        for index, (key, (name, mark, category, kind, net, protocol, register, text_, models)) in enumerate(PRODUCTS.items()):
            moment = later(20 + index * 25)
            product = self.products[key] = self.ensure('iot_product', ('product_key', mark), '/iot/product/create', moment, name=name, productKey=mark, categoryId=self.categories[category], description=text_,
                                                       deviceType=kind, netType=net, protocolType=protocol, serializeType='json', registerEnabled=register)
            status = lib.one('SELECT status FROM iot_product WHERE id = %s', product)['status']
            known = {row['identifier']: row['id'] for row in lib.rows('SELECT id, identifier FROM iot_thing_model WHERE product_id = %s AND deleted = 0', product)}
            for order, model in enumerate(models):
                if model['identifier'] not in known and status == 0:
                    known[model['identifier']] = lib.api('admin', 'POST', '/iot/thing-model/create', {**model, 'productId': product, 'productKey': mark})
                if model['identifier'] in known:
                    self.dated.append(('iot_thing_model', known[model['identifier']], moment + dt.timedelta(minutes=order + 1), 'mengqiu'))
            self.models[key] = known
            if status == 0 and key != 'LC':  # 灯控面板还在开发
                lib.api('admin', 'PUT', f'/iot/product/update-status?id={product}&status=1')
        self.groups = {name: self.ensure('iot_device_group', ('name', name), '/iot/device-group/create', later(300 + index), name=name, status=ENABLED, description=text) for index, (name, text) in enumerate(GROUPS)}
        self.devices = {}
        for index, (name, title, kind, gateway, group, place, state) in enumerate(DEVICES):
            moment = later(330 + index * 4) if state != 'new' else self.when(-2, '16:05') + dt.timedelta(minutes=index) if index < len(DEVICES) - 1 else self.when(0, '10:12')
            spread = self.kit.dice(f'iot-place-{name}')
            more = dict(latitude=round(place[0] + spread.uniform(-0.0012, 0.0012), 6), longitude=round(place[1] + spread.uniform(-0.0012, 0.0012), 6)) if place else {}
            if kind == 'GW':
                more['config'] = json.dumps({'uploadInterval': 60, 'spoolDays': 7, 'ntpServer': 'ntp.example.com', 'backupLink': '_HQ_' in name})
            self.devices[name] = self.ensure('iot_device', ('device_name', name), '/iot/device/create', moment, deviceName=name, nickname=title, serialNumber=f'{PRODUCTS[kind][1][:4]}2609{index + 1:04d}', productId=self.products[kind],
                                             gatewayId=self.devices.get(gateway), groupIds=[self.groups[group]], **more)
        for index, name in enumerate(('PM600_HQ_3F', 'PM600_ROOM')):
            self.modbus(name, index)

    def modbus(self, name, index):
        """电表的寄存器表：平台直接轮询。"""
        device = self.devices[name]
        if not lib.one('SELECT id FROM iot_device_modbus_config WHERE device_id = %s AND deleted = 0', device):
            lib.api('admin', 'POST', '/iot/device-modbus-config/save', {'deviceId': device, 'ip': f'192.168.10.{51 + index}', 'port': 502, 'slaveId': 1, 'timeout': 3000, 'retryInterval': 10000, 'mode': 1, 'frameFormat': 1, 'status': ENABLED})
        known = {row['identifier'] for row in lib.rows('SELECT identifier FROM iot_device_modbus_point WHERE device_id = %s AND deleted = 0', device)}
        for order, (field, scale) in enumerate([('voltage', 1), ('current', 1), ('activePower', 0.001), ('powerFactor', 1), ('energy', 0.01)]):
            if field not in known:
                lib.api('admin', 'POST', '/iot/device-modbus-point/create', {'deviceId': device, 'thingModelId': self.models['PM'][field], 'functionCode': 3, 'registerAddress': 4096 + order * 2, 'registerCount': 2,
                                                                             'byteOrder': 'ABCD', 'rawDataType': 'FLOAT', 'scale': scale, 'pollInterval': 30000, 'status': ENABLED})

    # ---------- 上报历史 ----------

    def happened(self):
        """有过的设备事件。"""
        return [('LK220_PANTRY', self.when(-3, '08:06'), 'leak', {'position': 2}), ('TH100_YS_02', self.when(-5, '10:02'), 'batteryLow', {'battery': 14}), ('TH100_WH_02', self.when(-1, '10:02'), 'batteryLow', {'battery': 14})]

    def last_log(self, device):
        found = lib.api('admin', 'GET', '/iot/device/message/page', {'pageNo': 1, 'pageSize': 1, 'deviceId': device, 'method': POST})['list']
        return dt.datetime.fromtimestamp(found[0]['ts'] / 1000) if found else None

    def history(self):
        """补属性历史和漏水事件，返回投递的条数。"""
        begun, queue = self.telemetry.start, []
        now = self.kit.NOW - dt.timedelta(minutes=5)
        for name, _, kind, _, _, _, state in DEVICES:
            if state == 'new':
                continue
            stop = min(self.when(*QUIET[name]), now) if name in QUIET else now
            last = self.last_log(self.devices[name]) or begun - dt.timedelta(minutes=1)
            queue += [(moment, name, POST, self.telemetry.read(name, kind, moment)) for moment in self.telemetry.slots(name, kind, stop) if moment > last]
        for name, moment, identifier, value in self.happened():
            last = self.last_log(self.devices[name])
            if begun <= moment <= now and (not last or last < moment):
                queue.append((moment, name, EVENT, {'identifier': identifier, 'value': value, 'time': lib.ms(moment)}))
        if not queue:
            return 0
        try:
            redis = Redis()
            groups = redis.call('XINFO', 'GROUPS', STREAM)
        except (OSError, RuntimeError, lib.ApiError) as error:
            lib.log(f'物联网：连不上消息总线，跳过历史属性（{error}）')
            return 0
        lib.check(groups, '后端没有在消费设备消息')
        queue.sort(key=lambda item: item[:2])
        for start in range(0, len(queue), 200):
            batch = queue[start:start + 200]
            for moment, name, method, values in batch:
                number = message_id(self.devices[name], moment, method)
                message = {'id': number, 'requestId': number, 'reportTime': lib.ms(moment), 'spoolTime': lib.ms(moment), 'deviceId': self.devices[name], 'tenantId': lib.TENANT_ID, 'method': method, 'params': values}
                redis.send('XADD', STREAM, '*', 'payload', json.dumps(message, ensure_ascii=False))
            for _ in batch:
                redis.reply()
        until = time.time() + 600
        while redis.lag():
            lib.check(time.time() < until, '后端迟迟没有处理完历史消息，稍后重跑即可接着补')
            time.sleep(1)
        return len(queue)

    def live(self):
        """在线设备此刻各上报一次，后端据此置为在线。"""
        count = 0
        for name, _, kind, _, _, _, state in DEVICES:
            device = self.devices[name]
            last = self.last_log(device)
            online = lib.one('SELECT state FROM iot_device WHERE id = %s', device)['state'] == ONLINE
            if state != 'on' or online and last and self.kit.NOW - last < dt.timedelta(minutes=30):
                continue
            lib.api('admin', 'POST', '/iot/device/message/send', {'deviceId': device, 'method': POST, 'params': self.telemetry.read(name, kind, self.kit.NOW.replace(second=0))})
            count += 1
        return count

    def journal(self):
        """直接写时序库的日志：下行指令（一行请求、一行设备回复）和上下线。编号固定，时序库按编号去重。"""
        plan, rows = [], []
        for offset in range(-6, 1):
            plan += [(offset, '08:45', 'DP300_HQ_301', INVOKE, 'refresh', {'title': '产品周会', 'period': '09:30-10:30'}), (offset, '13:20', 'DP300_HQ_302', INVOKE, 'refresh', {'title': '客户方案沟通', 'period': '14:00-15:00'}),
                     (offset, '17:30', 'SP400_HQ_SIGN', SET, None, {'power': 1}), (offset, '18:40', 'SP400_HQ_301', SET, None, {'power': 1})]
        plan += [(-5, '10:20', 'GW200_HQ_3F', INVOKE, 'syncChildren', {}), (-4, '09:15', 'TH100_WH_01', INVOKE, 'calibrate', {'offset': -0.3}), (-2, '11:05', 'GW200_TL_01', SET, None, {'uploadInterval': 60}), (-1, '09:40', 'TH100_HQ_3F', SET, None, {'reportInterval': 600})]
        text = lambda value: 'null' if value is None else "'" + (value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)).replace("'", "''") + "'"

        def write(stamp, name, number, upstream, method, identifier, request, payload=None, data=None, code=None, note=None):
            rows.append(f"(cast({stamp * 1000} as timestamp), {self.devices[name]}, '{number}', {stamp}, {lib.TENANT_ID}, null, {str(upstream).lower()}, {str(code is not None).lower()}, {text(identifier)}, '{request}', '{method}', "
                        f"{text(payload)}, {text(data)}, {'null' if code is None else code}, {text(note)}, null)")

        for offset, at, name, method, identifier, values in plan:
            moment = self.when(offset, at)
            if self.telemetry.start <= moment <= self.kit.NOW:
                stamp, request = lib.ms(moment), message_id(self.devices[name], moment, method)
                write(stamp, name, request, False, method, identifier, request, {'identifier': identifier, 'inputParams': values} if identifier else values)
                write(stamp + 800, name, message_id(self.devices[name], moment, method + '-reply'), True, method, identifier, request, None, {'count': sum(1 for row in DEVICES if row[3] == name)} if identifier == 'syncChildren' else {}, 0, '成功')
        for name, down, up in self.outages():
            for moment, state in ((down, OFFLINE), (up, ONLINE)):
                if moment and self.telemetry.start <= moment <= self.kit.NOW:
                    for child in [name] + [row[0] for row in DEVICES if row[3] == name]:
                        number = message_id(self.devices[child], moment, STATE)
                        write(lib.ms(moment), child, number, True, STATE, str(state), number, {'state': state})
        try:
            for start in range(0, len(rows), 12):
                questdb('INSERT INTO device_message (ts, device_id, id, report_time, tenant_id, server_id, upstream, reply, identifier, request_id, method, params, data, code, msg, raw) VALUES ' + ', '.join(rows[start:start + 12]))
        except OSError as error:
            lib.log(f'物联网：连不上时序库，跳过下行指令和上下线记录（{error}）')
            return 0
        return len(rows)

    def outages(self):
        """网关离线过的时段：(网关, 离线, 恢复)。"""
        return [('GW200_TL_01', self.when(-6, '09:12'), self.when(-6, '10:05')), ('GW200_WH_01', self.when(-4, '12:31'), self.when(-4, '12:38')), ('GW200_YS_01', self.when(-1, '03:41'), None)]

    # ---------- 场景联动 ----------

    def rules(self):
        """场景规则。重跑时状态恢复成下面写的样子。"""
        target = lambda kind, name=None: {'productId': self.products[kind], 'deviceId': self.devices[name] if name else 0}  # 0 表示该产品的全部设备
        post = lambda kind, name, field, operator, value, *limits: {'type': 2, **target(kind, name), 'identifier': field, 'operator': operator, 'value': str(value), 'conditionGroups': [list(limits)] if limits else []}
        happen = lambda kind, field: {'type': 3, **target(kind), 'identifier': field, 'conditionGroups': []}
        timer = lambda cron: {'type': 100, 'cronExpression': cron, 'conditionGroups': []}
        change = lambda name, field, value: {'type': 1, **target('SP', name), 'identifier': field, 'params': json.dumps({field: value})}
        invoke = lambda kind, name, field, **values: {'type': 2, **target(kind, name), 'identifier': field, 'params': json.dumps(values, ensure_ascii=False)}
        alert = {'type': 100}
        plan = [
            ('机房温度过高', ENABLED, '任一列机柜高于 28°C 时告警', [post('TH', 'TH100_ROOM_A', 'temperature', '>', 28), post('TH', 'TH100_ROOM_B', 'temperature', '>', 28)], [alert]),
            ('机房温度恢复', ENABLED, '回落到 26°C 以下时关闭告警', [post('TH', 'TH100_ROOM_A', 'temperature', '<', 26), post('TH', 'TH100_ROOM_B', 'temperature', '<', 26)], [{'type': 101, 'alertConfigId': 1}]),
            ('网关离线', ENABLED, '网关离线后，下面的传感器都收不到数据', [{'type': 1, **target('GW'), 'operator': '=', 'value': str(OFFLINE), 'conditionGroups': []}], [alert]),
            ('样品仓湿度超标', ENABLED, '货架区高于 70%RH 时告警', [post('TH', 'TH100_WH_01', 'humidity', '>', 70)], [alert]),
            ('检测到漏水', ENABLED, '机房和茶水间的检测绳', [happen('LK', 'leak')], [alert]),
            ('传感器电量不足', ENABLED, '低于 15% 时设备会主动上报', [happen('TH', 'batteryLow')], [alert]),
            ('冷库温度过高', ENABLED, '远山冷链试点，高于 -15°C 时告警', [post('TH', 'TH100_YS_01', 'temperature', '>', -15), post('TH', 'TH100_YS_02', 'temperature', '>', -15)], [alert]),
            ('会议室二氧化碳偏高', DISABLED, '工作时间高于 1000ppm，阈值还在观察', [post('AQ', None, 'co2', '>', 1000, {'type': 100, 'operator': 'time_between', 'param': '09:00:00,18:30:00'})], [alert]),
            ('插座过流保护', DISABLED, '饮水机电流高于 9A 时断电，等物业确认', [post('SP', 'SP400_HQ_PANTRY', 'current', '>', 9)], [invoke('SP', 'SP400_HQ_PANTRY', 'cutoff')]),
            ('下班关闭投影插座', DISABLED, '每天 20:00 执行，加班会议的例外还没定', [timer('0 0 20 * * ?')], [change('SP400_HQ_301', 'power', 0)]),
            ('周一刷新门牌', DISABLED, '每周一 08:00 显示本周安排', [timer('0 0 8 ? * MON')], [invoke('DP', None, 'refresh', title='本周安排', period='09:00-18:00')]),
        ]
        self.scenes = {}
        for index, (name, status, note, triggers, actions) in enumerate(plan):
            number = self.scenes[name] = self.ensure('iot_scene_rule', ('name', name), '/iot/scene-rule/create', self.made + dt.timedelta(days=2, minutes=index * 18), name=name, description=note, status=status, triggers=triggers, actions=actions)
            if status == DISABLED or lib.one('SELECT status FROM iot_scene_rule WHERE id = %s', number)['status'] != status:
                lib.api('admin', 'PUT', '/iot/scene-rule/update-status', {'id': number, 'status': status})  # 停用时会同时暂停定时任务

    # ---------- 告警、升级 ----------

    def alerts(self, book):
        """告警配置和记录。没有对应的消息模板时接口不让建配置，所以直接写库。"""
        configs = [  # 名称, 级别（1 提示 3 警告 5 错误）, 状态, 说明, 接收人
            ('机房温度过高', 5, ENABLED, '先看空调，再看机柜负载', ('mengqiu', 'guomingyuan', 'admin')), ('网关离线', 3, ENABLED, '超过 10 分钟没有恢复要打电话确认供电', ('mengqiu', 'admin')),
            ('样品仓湿度超标', 3, ENABLED, '检查除湿机水箱', ('zhaoheng', 'admin')), ('检测到漏水', 5, ENABLED, '先关总阀，再联系物业', ('zhaoheng', 'mengqiu', 'admin')),
            ('传感器电量不足', 1, ENABLED, '随下一次巡检更换电池', ('zhaoheng',)), ('冷库温度过高', 5, ENABLED, '由客户成功联系现场', ('chengan', 'qinzhu')), ('会议室二氧化碳偏高', 1, DISABLED, '阈值确定后启用', ('zhaoheng',)),
        ]
        self.configs = {}
        for index, (name, level, status, note, people) in enumerate(configs):
            self.configs[name] = book.add('alert_config', self.made + dt.timedelta(days=3, minutes=index * 12), by='mengqiu', name=name, description=note, level=level, status=status, scene_rule_ids=str(self.scenes[name]),
                                          receive_user_ids=','.join(str(lib.user_id(who)) for who in people), receive_types='3', notify_template_code='iot_alert_notify')
        air, trip, damp = '空调滤网堵塞，清洗后 16:50 回落', '样品仓换插座，短时断电', '除湿机水箱满了自动停机，已倒水重启'
        plan = [  # 配置, 设备, 工作日, 时间, 处理人, 多少分钟后处理, 处理结果
            ('网关离线', 'GW200_TL_01', -6, '09:12', 'mengqiu', 70, '客户现场停电检修，10:05 恢复'), ('机房温度过高', 'TH100_ROOM_A', -6, '14:00', 'mengqiu', 170, air), ('机房温度过高', 'TH100_ROOM_A', -6, '15:00', 'mengqiu', 110, air), ('机房温度过高', 'TH100_ROOM_B', -6, '15:00', 'mengqiu', 110, air),
            ('冷库温度过高', 'TH100_YS_01', -5, '02:00', 'chengan', 460, '除霜时库门没有关严，客户已处理'), ('冷库温度过高', 'TH100_YS_01', -5, '03:00', 'chengan', 400, '除霜时库门没有关严，客户已处理'), ('传感器电量不足', 'TH100_YS_02', -5, '10:02', 'qinzhu', 55, '客户已更换电池'),
            ('网关离线', 'GW200_WH_01', -4, '12:31', 'zhaoheng', 25, trip), ('样品仓湿度超标', 'TH100_WH_01', -4, '19:00', 'zhaoheng', 790, damp), ('样品仓湿度超标', 'TH100_WH_01', -4, '20:00', 'zhaoheng', 730, damp),
            ('检测到漏水', 'LK220_PANTRY', -3, '08:06', 'zhaoheng', 48, '水槽下的软管接头渗水，已换垫圈'), ('网关离线', 'GW200_YS_01', -1, '03:41', None, 0, None), ('传感器电量不足', 'TH100_WH_02', -1, '10:02', None, 0, None), ('样品仓湿度超标', 'TH100_WH_01', 0, '05:00', None, 0, None),
        ]
        events = {(name, moment): {'identifier': identifier, 'value': value, 'time': lib.ms(moment)} for name, moment, identifier, value in self.happened()}
        kinds, latest = {row[0]: row[2] for row in DEVICES}, {}
        found = []
        for title, name, offset, at, who, minutes, remark in plan:
            begun, kind = self.when(offset, at), kinds[name]
            if title == '网关离线':
                moment, method, values = begun, STATE, {'state': OFFLINE}
            elif (name, begun) in events:
                moment, method, values = begun, EVENT, events[(name, begun)]
            else:  # 取这个时间之后的第一次上报
                moment = next(slot for slot in self.telemetry.slots(name, kind, begun + dt.timedelta(hours=2)) if slot >= begun)
                method, values = POST, self.telemetry.read(name, kind, moment)
            done = moment + dt.timedelta(minutes=minutes)
            if moment <= self.kit.NOW:
                found.append((moment, title, name, kind, method, values, who if done <= self.kit.NOW else None, done, remark))
        for moment, title, name, kind, method, values, who, done, remark in sorted(found, key=lambda item: item[0]):
            device, config = self.devices[name], self.configs[title]
            number = message_id(device, moment, method)
            row = book.add('alert_record', moment + dt.timedelta(seconds=1), config_id=config['id'], config_name=title, config_level=config['level'], scene_rule_id=self.scenes[title], product_id=self.products[kind], device_id=device, process_status=False, device_message={
                'id': number, 'reportTime': lib.ms(moment), 'deviceId': device, 'tenantId': lib.TENANT_ID, 'serverId': None, 'requestId': number, 'method': method, 'params': values, 'data': None, 'code': None, 'msg': None})
            if who:
                book.touch(row, done, by=who, process_status=True, process_remark=remark)
            latest[title] = moment
        lib.sql(';\n'.join(f'UPDATE iot_scene_rule SET last_trigger_time = {lib.quote(moment)} WHERE id = {self.scenes[title]}' for title, moment in latest.items()))

    def firmware(self):
        """固件走接口：后端会下载文件并计算摘要。文件是脚本生成的占位内容。"""
        plan = [  # 产品, 名称, 版本, 说明, 工作日
            ('GW', '边缘网关固件', '2.3.1', '修复子设备断连后状态不更新', -27), ('TH', '温湿度传感器固件', '1.6.2', '低电量时自动延长上报周期', -18), ('DP', '会议室门牌固件', '1.2.0', '日程变化时局部刷新，减少闪屏', -12),
            ('GW', '边缘网关固件', '2.4.0', '断网暂存由 3 天延长到 7 天，支持备用网口自动切换', -8), ('SP', '智能插座固件', '1.1.4', '修正小功率时的电量误差', -3),
        ]
        self.firmwares = {}
        for kind, name, version, note, offset in plan:
            found = lib.one('SELECT id FROM iot_ota_firmware WHERE product_id = %s AND version = %s AND deleted = 0', self.products[kind], version)
            if not found:
                head = f'{PRODUCTS[kind][0]} firmware {version}\n'.encode()
                url = lib.upload('mengqiu', f'{PRODUCTS[kind][1][:5].lower()}-{version}.bin', head + bytes(self.kit.dice(f'iot-firmware-{kind}-{version}').randrange(256) for _ in range(40960 + 2048 * len(note))), 'iot/firmware')
                found = {'id': lib.api('admin', 'POST', '/iot/ota/firmware/create', {'name': name, 'description': note, 'version': version, 'productId': self.products[kind], 'fileUrl': url})}
            self.firmwares[kind, version] = found['id']
            self.dated.append(('iot_ota_firmware', found['id'], self.when(offset, '15:20'), 'mengqiu'))

    def upgrades(self, book):
        """升级任务和每台设备的记录。真正推送要网关在线，这里只留下记录。"""
        whole, wait, pushed, running, good, bad, dropped = [row[0] for row in DEVICES if row[6] != 'new'], 0, 10, 20, 30, 40, 50
        of = lambda kind: [row[0] for row in DEVICES if row[2] == kind and row[0] in whole]
        plan = [  # 固件, 任务, 说明, 状态（10 进行中 20 已结束 30 已取消）, 工作日, 时间, {设备: (状态, 进度, 说明)}；None 表示全部设备
            (('GW', '2.3.1'), '全部网关升级', '晚上执行，避开上班时间', 20, -26, '20:00', None, {name: (good, 100, '升级成功') for name in of('GW')}),
            (('TH', '1.6.2'), '全部传感器升级', '两台升级后发现上报周期不对，先取消', 30, -17, '14:10', None, {name: (good, 100, '升级成功') if index < 2 else (dropped, 0, '管理员手动取消升级任务（批量）') for index, name in enumerate(of('TH'))}),
            (('DP', '1.2.0'), '全部门牌升级', None, 20, -11, '19:30', None, {'DP300_HQ_301': (good, 100, '升级成功'), 'DP300_HQ_302': (bad, 35, '下载超时'), 'DP300_HQ_403': (good, 100, '升级成功')}),
            (('DP', '1.2.0'), '302 门牌重试', '换到离路由器近的位置后重试', 20, -10, '10:15', 'some', {'DP300_HQ_302': (good, 100, '升级成功')}),
            (('GW', '2.4.0'), '总部网关先行', '观察两天再升级客户现场', 20, -7, '20:00', 'some', {name: (good, 100, '升级成功') for name in ('GW200_HQ_3F', 'GW200_HQ_4F', 'GW200_WH_01')}),
            (('GW', '2.4.0'), '客户现场网关升级', '远山冷链离线，恢复后自动继续', 10, -2, '21:00', 'some', {'GW200_TL_01': (good, 100, '升级成功'), 'GW200_YS_01': (wait, 0, None)}),
            (('SP', '1.1.4'), '插座试点升级', '先升级前台和投影', 10, 0, '09:50', 'some', {'SP400_HQ_SIGN': (running, 60, '正在写入'), 'SP400_HQ_301': (pushed, 0, None)}),
        ]
        self.current = {}  # 设备 → 现在的固件
        for (kind, version), name, note, status, offset, at, some, records in plan:
            begun = self.when(offset, at)
            if begun > self.kit.NOW:
                continue
            target = self.firmwares[kind, version]
            ended = begun + dt.timedelta(minutes=26) if status != 10 else begun
            task = book.add('ota_task', begun, by='mengqiu', name=name, description=note, firmware_id=target, product_id=self.products[kind], status=status, device_scope=2 if some else 1, device_total_count=len(records), device_success_count=sum(1 for row in records.values() if row[0] == good))
            task['update_time'] = ended
            for index, (device, (state, progress, text_)) in enumerate(records.items()):
                row = book.add('ota_task_record', begun, by='mengqiu', firmware_id=target, task_id=task['id'], device_id=self.devices[device], from_firmware_id=self.current.get(device), status=state, progress=progress, description=text_)
                row['update_time'] = min(begun + dt.timedelta(minutes=0 if state == wait else 4 + index * 3), self.kit.NOW)
                if state == good:
                    self.current[device] = target

    # ---------- 数据流转、影子 ----------

    def flows(self):
        """去向都是示例域名；唯一启用的规则指向还没有设备的产品，不会真的往外发。"""
        sinks = [  # 名称, 状态, 说明, 类型, 配置
            ('生产看板接口', ENABLED, '每条属性一次请求', 1, {'url': 'https://board.example.com/api/telemetry', 'method': 'POST', 'headers': {'Content-Type': 'application/json'}, 'query': {}, 'body': ''}),
            ('联调消息服务', ENABLED, '研发联调用', 10, {'url': 'tcp://mqtt.example.com:1883', 'username': 'iot_debug', 'password': '', 'clientId': 'iot-forward', 'topic': 'debug/telemetry'}),
            ('能耗库', ENABLED, '只写电表读数', 20, {'jdbcUrl': 'jdbc:mysql://energy-db.example.com:3306/energy', 'username': 'iot_writer', 'password': '', 'tableName': 'meter_reading'}),
            ('值班台推送', ENABLED, '客户成功的值班页面', 3, {'serverUrl': 'wss://duty.example.com/iot'}), ('数据平台', DISABLED, '等平台开通主题', 32, {'bootstrapServers': 'kafka.example.com:9092', 'username': '', 'password': '', 'ssl': False, 'topic': 'iot-telemetry'}),
            ('大屏缓存', DISABLED, '大屏改为直接查接口，暂不使用', 21, {'host': 'cache.example.com', 'port': 6379, 'password': '', 'database': 2, 'dataStructure': 1, 'topic': 'screen:telemetry'}),
            ('旧楼控系统', DISABLED, '对方下个月停用', 2, {'host': 'bms.example.com', 'port': 9001}),
        ]
        sink = {name: self.ensure('iot_data_sink', ('name', name), '/iot/data-sink/create', self.made + dt.timedelta(days=6, minutes=index * 15), name=name, status=status, description=note, type=kind, config={'type': str(kind), **config})
                for index, (name, status, note, kind, config) in enumerate(sinks)}
        source = lambda kind, name, method, field: {'method': method, 'productId': self.products[kind], 'deviceId': self.devices[name] if name else 0, 'identifier': field}
        rules = [
            ('灯控面板联调', ENABLED, '面板上电后，数据直接转到联调消息服务', [source('LC', None, POST, 'channel1'), source('LC', None, POST, 'scene')], ['联调消息服务']),
            ('机房温度送生产看板', DISABLED, '看板接口上线后启用', [source('TH', 'TH100_ROOM_A', POST, 'temperature'), source('TH', 'TH100_ROOM_B', POST, 'temperature')], ['生产看板接口']),
            ('电表读数入能耗库', DISABLED, '等能耗库建表', [source('PM', None, POST, 'energy'), source('PM', None, POST, 'activePower')], ['能耗库']),
            ('漏水事件推值班台', DISABLED, '先用站内信，值班台试运行后再切换', [source('LK', None, EVENT, 'leak')], ['值班台推送', '生产看板接口']),
        ]
        for index, (name, status, note, sources, targets) in enumerate(rules):
            self.ensure('iot_data_rule', ('name', name), '/iot/data-rule/create', self.made + dt.timedelta(days=7, minutes=index * 20), name=name, status=status, description=note, sourceConfigs=sources, sinkIds=[sink[target] for target in targets])

    def shadows(self):
        """三台设备有期望值，其中一台还没有同步到设备。"""
        for name, values in (('TH100_HQ_3F', {'reportInterval': 600}), ('GW200_TL_01', {'uploadInterval': 60}), ('SP400_HQ_SIGN', {'power': 0})):
            device = self.devices[name]
            if not lib.one('SELECT id FROM iot_device_shadow WHERE device_id = %s AND deleted = 0', device):
                lib.api('admin', 'PUT', '/iot/device/shadow/update-desired', {'deviceId': device, 'desired': values})

    # ---------- 收尾 ----------

    def settle(self):
        """设备的上线、离线、激活时间和当前固件；最后借更新分组的接口清掉设备缓存。"""
        back = {name: up for name, _, up in self.outages()}
        changes = []
        for index, (name, _, _, gateway, _, _, state) in enumerate(DEVICES):
            if state == 'new':
                continue
            active = self.made + dt.timedelta(minutes=336 + index * 4)
            online = back.get(gateway or name) or active
            fields = {'active_time': active, 'online_time': online, 'state': ONLINE if state == 'on' else OFFLINE, 'firmware_id': self.current.get(name)}
            if state == 'off':
                fields['offline_time'] = self.when(-1, '03:41') if (gateway or name) == 'GW200_YS_01' else self.when(*QUIET[name]) + dt.timedelta(minutes=10)
            elif back.get(gateway or name):
                fields['offline_time'] = {gateway_: down for gateway_, down, _ in self.outages()}[gateway or name]
            changes.append(f'UPDATE iot_device SET {", ".join(f"{key} = {lib.quote(value)}" for key, value in fields.items())} WHERE id = {self.devices[name]}')
        lib.sql(';\n'.join(changes))
        for table, number, moment, by in self.dated:
            lib.backdate(table, number, moment, by=by)
        for group in GROUPS:
            lib.api('admin', 'PUT', '/iot/device/update-group', {'ids': [self.devices[row[0]] for row in DEVICES if row[4] == group[0]], 'groupIds': [self.groups[group[0]]]})


def run(ctx, kit):
    names = kit.tables('iot_')
    if kit.foreign(names, f"SELECT id FROM iot_product WHERE product_key = '{PRODUCTS['GW'][1]}'"):
        lib.log('物联网：已有其他数据，跳过')
        return
    site, book = Site(kit), kit.Book('iot_')
    site.master()
    points = site.history()
    lines = site.journal()
    fresh = site.live()
    site.rules()
    site.alerts(book)
    site.firmware()
    site.upgrades(book)
    site.flows()
    site.shadows()
    book.verify()
    own = ['iot_alert_config', 'iot_alert_record', 'iot_ota_task', 'iot_ota_task_record']  # 这几张表整段重写，其余按标识沿用
    kit.reset(own)
    book.save()
    kit.reserve(own)
    site.settle()
    lib.log(f'物联网：{len(PRODUCTS)} 个产品、{len(DEVICES)} 台设备；补 {points} 条上报、{lines} 条日志，{fresh} 台刚刚上报；{len(book.of("alert_record"))} 条告警、{len(book.of("ota_task"))} 个升级任务')
