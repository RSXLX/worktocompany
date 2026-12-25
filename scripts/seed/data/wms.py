"""仓储演示数据：办公物资、活动物料和售后备件的三个仓库。

库存、库存流水全部由单据推算：先把单据按时间排好，已完成的单据逐张过账，和后端完成单据时的算法一致。
"""
import collections
import datetime as dt
from decimal import Decimal as D

import lib

DONE, DRAFT, VOID = 4, 0, 5  # 已完成、草稿、已作废
RECEIPT, SHIPMENT, MOVEMENT, CHECK = 1, 2, 3, 4  # 库存流水里的单据类型
PRODUCE, BUY, REFUND, RETURN = 100, 101, 102, 103  # 入库：生产、采购、退货、归还
BACK, SELL, USE = 200, 201, 202  # 出库：退货、销售、生产

WAREHOUSES = {  # 键: (名称, 说明)
    'MAIN': ('松湖总仓', '办公用品、活动物料的主仓，工作日 9:00-18:00 收发货'),
    'FRONT': ('临溪前置仓', '服务临溪片区，存放售后备件和安装辅材'),
    'SHOW': ('展会周转仓', '办展前两周启用，撤展后一周内清回总仓'),
}
CATEGORIES = [  # 名称, 上级, 是否停用
    ('办公用品', None, 0), ('书写用具', '办公用品', 0), ('纸品本册', '办公用品', 0), ('桌面收纳', '办公用品', 0),
    ('数码配件', None, 0), ('线材转接', '数码配件', 0), ('电源配件', '数码配件', 0), ('电脑外设', '数码配件', 0),
    ('活动物料', None, 0), ('服装礼品', '活动物料', 0), ('展具物料', '活动物料', 0),
    ('售后备件', None, 0), ('终端备件', '售后备件', 0), ('安装辅材', '售后备件', 0),
    ('清洁防护', None, 0), ('节日礼盒', '活动物料', 1),
]
BRANDS = ['墨笺', '云折', '榆格', '回路', '织野', '半盏', '砺工', '素白', '示例定制']
ITEMS = {  # 键: (名称, 分类, 单位, 品牌, 备注, [(规格, 成本价, 销售价, (长, 宽, 高), 毛重)])
    'PEN': ('中性笔 0.5mm', '书写用具', '支', '墨笺', '整盒 12 支，零散领用按支出库', [('黑色', '1.10', '2.50', (14.5, 1.1, 1.1), 0.012), ('蓝色', '1.10', '2.50', (14.5, 1.1, 1.1), 0.012), ('红色', '1.10', '2.50', (14.5, 1.1, 1.1), 0.012)]),
    'MARK': ('白板笔', '书写用具', '支', '墨笺', None, [('黑色', '2.30', '4.50', (13.8, 1.8, 1.8), 0.021), ('红色', '2.30', '4.50', (13.8, 1.8, 1.8), 0.021)]),
    'A4': ('复印纸 A4 70g', '纸品本册', '箱', '墨笺', '每箱 5 包，每包 500 张', [('5 包/箱', '118.00', '149.00', (31, 22, 27), 12.2)]),
    'NOTE': ('线圈笔记本 A5', '纸品本册', '本', '墨笺', None, [('藏青色', '8.60', '16.00', (21, 14.8, 1.2), 0.21), ('米白色', '8.60', '16.00', (21, 14.8, 1.2), 0.21)]),
    'STICK': ('便利贴 76×76mm', '纸品本册', '本', '墨笺', None, [('黄色', '1.80', '3.90', (7.6, 7.6, 1), 0.052), ('四色混装', '2.40', '4.90', (7.6, 7.6, 1), 0.052)]),
    'BOX': ('桌面收纳盒', '桌面收纳', '个', '榆格', None, [('三格', '12.50', '26.00', (24, 12, 11), 0.38), ('五格', '17.80', '35.00', (32, 14, 12), 0.55)]),
    'RISER': ('显示器增高架', '桌面收纳', '个', '榆格', '承重 25 千克', [('原木色 55cm', '46.00', '89.00', (56, 24, 6), 2.4)]),
    'LAN': ('六类网线', '线材转接', '条', '回路', None, [('1 米', '3.20', '8.00', (12, 10, 2), 0.045), ('3 米', '5.60', '12.00', (14, 12, 2.5), 0.11), ('10 米', '14.50', '28.00', (18, 16, 4), 0.34)]),
    'VID': ('高清视频线', '线材转接', '条', '回路', None, [('1.5 米', '13.80', '29.00', (15, 12, 3), 0.12), ('3 米', '19.50', '39.00', (18, 14, 3), 0.21)]),
    'DOCK': ('七合一扩展坞', '线材转接', '个', '云折', '含网口、视频口和读卡', [('深灰色', '96.00', '169.00', (12, 5.5, 1.6), 0.13)]),
    'STRIP': ('六位插线板', '电源配件', '个', '云折', None, [('1.8 米', '24.50', '45.00', (31, 6, 4), 0.52), ('3 米', '29.80', '55.00', (31, 6, 4), 0.64)]),
    'MOUSE': ('无线鼠标', '电脑外设', '个', '云折', None, [('黑色', '32.00', '59.00', (11, 6.5, 4), 0.09), ('白色', '32.00', '59.00', (11, 6.5, 4), 0.09)]),
    'KEYB': ('有线键盘', '电脑外设', '个', '云折', None, [('黑色', '45.00', '79.00', (45, 14, 3.5), 0.58)]),
    'SHIRT': ('活动文化衫', '服装礼品', '件', '织野', '纯棉，前胸印标', [(size, '28.00', '59.00', (30, 25, 2), 0.19) for size in ('S 码', 'M 码', 'L 码', 'XL 码')]),
    'TOTE': ('帆布袋', '服装礼品', '个', '织野', '展会伴手礼', [('本白色', '9.50', '25.00', (38, 34, 1), 0.16)]),
    'CUP': ('保温杯 480ml', '服装礼品', '个', '半盏', '客户拜访与展会用', [('墨绿色', '36.00', '79.00', (8, 8, 23), 0.36), ('米白色', '36.00', '79.00', (8, 8, 23), 0.36)]),
    'STAND': ('易拉宝展架', '展具物料', '套', '半盏', '画面单独印制', [('80×200cm', '68.00', '120.00', (88, 12, 12), 3.1)]),
    'CARD': ('桌面台卡架', '展具物料', '个', '半盏', None, [('A6 竖版', '6.50', '15.00', (11, 6, 16), 0.11)]),
    'BASE': ('传感器磁吸底座', '终端备件', '个', '示例定制', '适配 TH-100', [('白色', '4.20', '12.00', (8.6, 8.6, 0.9), 0.035)]),
    'BATT': ('3.6V 锂电池（备件）', '终端备件', '节', '示例定制', '单独装防静电袋，不与金属件混放', [('带连接线', '11.50', '28.00', (5, 1.8, 1.8), 0.024)]),
    'ADPT': ('12V 电源适配器（备件）', '终端备件', '个', '示例定制', '适配 GW-200', [('线长 1.5 米', '22.00', '48.00', (9, 6, 4), 0.19)]),
    'ANCH': ('膨胀螺丝安装包', '安装辅材', '包', '砺工', None, [('M6×40 十只装', '5.20', '15.00', (10, 7, 3), 0.18)]),
    'TAPE': ('免钉胶', '安装辅材', '支', '砺工', '保质期 18 个月', [('60g', '8.80', '19.90', (16, 4, 4), 0.09)]),
    'MASK': ('一次性口罩', '清洁防护', '盒', '素白', None, [('50 只装', '9.90', '19.90', (19, 10, 8), 0.17)]),
    'WIPE': ('酒精湿巾', '清洁防护', '包', '素白', None, [('80 抽', '6.80', '13.90', (20, 10, 6), 0.42)]),
}
MERCHANTS = [  # 名称, 类型（1 客户 2 供应商 3 两者都是）, 级别, 地址, 联系人, 手机尾号, 备注
    ('晴里办公用品商行', 2, 'A', '松湖市南湾街道文具城 2 层 16 号', '闻雨桐', '0301', '每周二、周五送货，满 500 元免运费'),
    ('云折数码配件有限公司', 2, 'A', '松湖市高新园创研路 21 号', '蒲星河', '0302', '质保一年，坏件当面换'),
    ('织野服饰加工厂', 2, 'B', '临溪市东塘工业园 31 号', '田小棠', '0303', '起订 100 件，打样 3 天'),
    ('半盏礼品设计工作室', 2, 'B', '松湖市艺术公园北门 7 号', '沙若溪', '0304', None),
    ('铆点五金制品厂', 2, 'C', '临溪市东塘工业园 27 号', '柯立群', '0106', None),
    ('霁川传感器件厂', 2, 'A', '临溪市云桥路 66 号', '霍知夏', '0104', '电池类走陆运'),
    ('素白日用品商行', 2, 'B', '松湖市老城区建设街 52 号', '辛禾', '0305', None),
    ('松屿共享办公有限公司', 1, 'A', '松湖市中央大道 88 号', '郁文彬', '0201', '收货需提前一天预约'),
    ('棠梨会议中心', 1, 'A', '松湖市会展路 2 号', '纪晓棠', '0202', None),
    ('云杉科创园运营有限公司', 1, 'B', '临溪市云杉路 1 号', '柳云舒', '0203', None),
    ('望舒酒店管理有限公司', 1, 'B', '松湖市滨江路 166 号', '岳望舒', '0204', None),
    ('芦苇健康体检中心', 1, 'C', '松湖市湖畔路 39 号', '芦清妍', '0206', None),
    ('余音活动策划工作室', 3, 'B', '松湖市会展路 15 号', '梁余音', '0306', '租借展具，也代做活动物料'),
    ('临溪安装服务队', 3, 'B', '临溪市学府路 8 号', '骆大江', '0307', '领备件上门安装，余料退回'),
]

# 单据：第几个工作日, 时刻, …, [(商品/第几个规格, 数量)], 状态
RECEIPTS = [  # 类型, 往来企业, 仓库, 业务单号, 备注
    (-44, '09:30', BUY, '晴里办公用品商行', 'MAIN', 'PO-1001', '开仓备货', 'PEN/0*600 PEN/1*300 PEN/2*200 MARK/0*120 MARK/1*60 A4/0*40 NOTE/0*150 NOTE/1*150 STICK/0*300 STICK/1*200', DONE),
    (-44, '14:00', BUY, '云折数码配件有限公司', 'MAIN', 'PO-1002', '开仓备货', 'LAN/0*200 LAN/1*200 LAN/2*80 VID/0*60 VID/1*40 DOCK/0*30 STRIP/0*60 STRIP/1*40 MOUSE/0*60 MOUSE/1*40 KEYB/0*50', DONE),
    (-43, '10:00', BUY, '晴里办公用品商行', 'MAIN', 'PO-1003', None, 'BOX/0*60 BOX/1*40 RISER/0*40', DONE),
    (-42, '10:20', BUY, '织野服饰加工厂', 'MAIN', 'PO-1004', '秋季发布会用', 'SHIRT/0*60 SHIRT/1*120 SHIRT/2*120 SHIRT/3*60 TOTE/0*300', DONE),
    (-42, '15:00', BUY, '半盏礼品设计工作室', 'MAIN', 'PO-1005', None, 'CUP/0*100 CUP/1*100 STAND/0*12 CARD/0*60', DONE),
    (-41, '09:40', BUY, '霁川传感器件厂', 'FRONT', 'PO-1006', '电池单独码放', 'BATT/0*200', DONE),
    (-41, '11:00', BUY, '铆点五金制品厂', 'FRONT', 'PO-1007', None, 'ANCH/0*150 ADPT/0*60 TAPE/0*80', DONE),
    (-40, '10:30', PRODUCE, None, 'FRONT', 'MO-0918', '外壳车间试产的底座，直接入前置仓', 'BASE/0*200', DONE),
    (-38, '14:30', BUY, '素白日用品商行', 'MAIN', 'PO-1009', None, 'MASK/0*80 WIPE/0*120', DONE),
    (-31, '16:10', RETURN, '余音活动策划工作室', 'MAIN', 'JH-0312', '借出的展架归还，少一个底脚已补', 'STAND/0*2 CARD/0*10', DONE),
    (-27, '10:15', BUY, '晴里办公用品商行', 'MAIN', 'PO-1016', None, 'A4/0*30 PEN/0*240 STICK/0*100', DONE),
    (-24, '15:20', REFUND, '松屿共享办公有限公司', 'MAIN', 'SR-0207', '插线板插孔偏紧，退回 2 个', 'STRIP/0*2', DONE),
    (-21, '09:50', BUY, '云折数码配件有限公司', 'MAIN', 'PO-1021', None, 'LAN/1*100 VID/0*40 DOCK/0*20', DONE),
    (-19, '11:10', BUY, '霁川传感器件厂', 'FRONT', 'PO-1023', '第二批电池', 'BATT/0*150', DONE),
    (-17, '14:05', RETURN, '临溪安装服务队', 'FRONT', 'JH-0318', '芦苇体检项目余料', 'ANCH/0*12 TAPE/0*3', DONE),
    (-14, '10:00', BUY, '织野服饰加工厂', 'MAIN', 'PO-1028', '冬季客户日用', 'SHIRT/1*60 SHIRT/2*60 TOTE/0*200', DONE),
    (-12, '15:40', PRODUCE, None, 'FRONT', 'MO-1127', '第二批磁吸底座', 'BASE/0*160', DONE),
    (-11, '09:20', BUY, '素白日用品商行', 'MAIN', 'PO-1031', '重复下单，已作废', 'MASK/0*40', VOID),
    (-9, '10:40', BUY, '晴里办公用品商行', 'MAIN', 'PO-1033', None, 'A4/0*30 NOTE/0*80 MARK/0*60', DONE),
    (-7, '14:15', REFUND, '望舒酒店管理有限公司', 'MAIN', 'SR-0211', '颜色发错，客户换米白色', 'CUP/0*6', DONE),
    (-6, '09:35', BUY, '半盏礼品设计工作室', 'MAIN', 'PO-1036', '年会伴手礼', 'CUP/0*60 CUP/1*60 CARD/0*40', DONE),
    (-4, '11:25', BUY, '铆点五金制品厂', 'FRONT', 'PO-1038', None, 'ANCH/0*100 ADPT/0*40 TAPE/0*60', DONE),
    (-3, '16:00', RETURN, '余音活动策划工作室', 'SHOW', 'JH-0326', '展会撤场归还', 'STAND/0*3 CARD/0*12', DONE),
    (-2, '10:10', BUY, '云折数码配件有限公司', 'MAIN', 'PO-1041', None, 'MOUSE/0*40 MOUSE/1*30 KEYB/0*20 STRIP/1*20', DONE),
    (-1, '15:30', BUY, '素白日用品商行', 'MAIN', 'PO-1043', '货到未清点', 'MASK/0*60 WIPE/0*80', DRAFT),
    (0, '09:15', BUY, '晴里办公用品商行', 'MAIN', 'PO-1044', None, 'PEN/0*360 PEN/1*120 STICK/1*100', DONE),
    (0, '10:30', PRODUCE, None, 'FRONT', 'MO-1204', '等车间送货', 'BASE/0*120', DRAFT),
]
SHIPMENTS = [  # 类型, 往来企业, 仓库, 业务单号, 备注
    (-39, '10:00', SELL, '松屿共享办公有限公司', 'MAIN', 'SO-2101', '新店开业', 'LAN/1*40 STRIP/0*20 PEN/0*100 NOTE/0*30', DONE),
    (-37, '14:20', SELL, '棠梨会议中心', 'MAIN', 'SO-2102', None, 'NOTE/1*60 PEN/0*120 CARD/0*20 MARK/0*20', DONE),
    (-36, '11:00', USE, None, 'MAIN', 'LL-0901', '组装车间领用', 'MASK/0*8 WIPE/0*10 STRIP/1*2', DONE),
    (-35, '15:10', SELL, '云杉科创园运营有限公司', 'FRONT', 'SO-2104', '门牌安装配套', 'BASE/0*30 BATT/0*40 ANCH/0*30', DONE),
    (-33, '09:45', SELL, '余音活动策划工作室', 'MAIN', 'SO-2106', '活动借用的伴手礼转销售', 'TOTE/0*60 SHIRT/1*30 SHIRT/2*30', DONE),
    (-32, '10:50', SELL, '望舒酒店管理有限公司', 'MAIN', 'SO-2107', None, 'CUP/0*30 CUP/1*30', DONE),
    (-30, '16:00', BACK, None, 'MAIN', 'TH-0105', '网线接头松动，退回云折数码', 'LAN/0*12', DONE),
    (-29, '10:30', SELL, '芦苇健康体检中心', 'FRONT', 'SO-2110', '药柜监测安装', 'BASE/0*24 BATT/0*24 TAPE/0*8 ANCH/0*20', DONE),
    (-28, '14:40', USE, None, 'MAIN', 'LL-0907', '行政部月度领用', 'A4/0*12 PEN/0*60 STICK/0*40 WIPE/0*20', DONE),
    (-26, '09:30', SELL, '松屿共享办公有限公司', 'MAIN', 'SO-2113', None, 'RISER/0*12 BOX/0*20 BOX/1*12', DONE),
    (-25, '15:30', SELL, '棠梨会议中心', 'MAIN', 'SO-2114', None, 'VID/1*16 LAN/2*20 DOCK/0*8', DONE),
    (-23, '11:15', SELL, '云杉科创园运营有限公司', 'FRONT', 'SO-2117', None, 'ADPT/0*12 BATT/0*36 BASE/0*36', DONE),
    (-22, '10:05', SELL, '余音活动策划工作室', 'MAIN', 'SO-2118', '客户改期，单据作废', 'SHIRT/0*20 SHIRT/3*20', VOID),
    (-20, '14:10', SELL, '望舒酒店管理有限公司', 'MAIN', 'SO-2120', None, 'NOTE/0*40 PEN/1*80 CARD/0*24', DONE),
    (-18, '09:55', SELL, '松屿共享办公有限公司', 'MAIN', 'SO-2123', '二号店补货', 'MOUSE/0*20 MOUSE/1*12 KEYB/0*18 LAN/1*60', DONE),
    (-16, '15:45', USE, None, 'MAIN', 'LL-0915', '组装车间领用', 'MASK/0*12 WIPE/0*16', DONE),
    (-15, '10:20', SELL, '云杉科创园运营有限公司', 'FRONT', 'SO-2126', None, 'BASE/0*40 BATT/0*48 ANCH/0*36 TAPE/0*10', DONE),
    (-13, '11:30', SELL, '棠梨会议中心', 'MAIN', 'SO-2129', None, 'A4/0*10 MARK/0*24 MARK/1*12 STICK/1*30', DONE),
    (-12, '09:40', BACK, None, 'FRONT', 'TH-0109', '适配器插头不匹配，退回铆点五金', 'ADPT/0*6', DONE),
    (-10, '14:25', SELL, '余音活动策划工作室', 'MAIN', 'SO-2133', '客户日活动', 'SHIRT/1*40 SHIRT/2*50 SHIRT/3*16 TOTE/0*120', DONE),
    (-9, '16:15', USE, None, 'MAIN', 'LL-0921', '行政部月度领用', 'A4/0*14 PEN/0*72 PEN/2*36 STICK/0*48', DONE),
    (-8, '10:45', SELL, '望舒酒店管理有限公司', 'MAIN', 'SO-2136', None, 'CUP/0*36 CUP/1*24', DONE),
    (-7, '09:25', SELL, '芦苇健康体检中心', 'FRONT', 'SO-2138', None, 'BATT/0*30 BASE/0*20', DONE),
    (-6, '15:05', SELL, '松屿共享办公有限公司', 'MAIN', 'SO-2140', None, 'LAN/1*48 STRIP/0*16 VID/0*24', DONE),
    (-5, '10:35', SELL, '云杉科创园运营有限公司', 'FRONT', 'SO-2142', '园区二期', 'BASE/0*48 BATT/0*60 ANCH/0*40 TAPE/0*16', DONE),
    (-4, '14:50', SELL, '余音活动策划工作室', 'SHOW', 'SO-2143', '展会现场直接提走', 'TOTE/0*80 CUP/0*20', DONE),
    (-3, '09:50', SELL, '棠梨会议中心', 'MAIN', 'SO-2145', None, 'NOTE/1*50 PEN/0*120 DOCK/0*6 CARD/0*20', DONE),
    (-2, '16:20', USE, None, 'MAIN', 'LL-0928', '组装车间领用', 'WIPE/0*14 MASK/0*10', DONE),
    (-1, '10:55', SELL, '望舒酒店管理有限公司', 'MAIN', 'SO-2148', None, 'CUP/1*36 NOTE/0*30', DONE),
    (-1, '16:40', SELL, '临溪安装服务队', 'FRONT', 'SO-2149', '等对方上门自提', 'ANCH/0*30 TAPE/0*12 BASE/0*30', DRAFT),
    (0, '10:20', SELL, '松屿共享办公有限公司', 'MAIN', 'SO-2150', None, 'RISER/0*8 KEYB/0*10 MOUSE/0*10', DONE),
    (0, '11:10', SELL, '棠梨会议中心', 'MAIN', 'SO-2151', '待拣货', 'STRIP/1*12 LAN/2*15', DRAFT),
]
MOVEMENTS = [  # 从, 到, 备注
    (-40, '15:00', 'MAIN', 'FRONT', '前置仓常备', 'LAN/1*30 STRIP/0*10 VID/0*8', DONE),
    (-34, '10:10', 'MAIN', 'SHOW', '秋季发布会布展', 'SHIRT/1*20 SHIRT/2*20 TOTE/0*80 STAND/0*6 CARD/0*10', DONE),
    (-29, '16:30', 'SHOW', 'MAIN', '撤展清回', 'SHIRT/1*6 SHIRT/2*4 STAND/0*6 CARD/0*10', DONE),
    (-18, '15:20', 'MAIN', 'FRONT', None, 'LAN/1*40 VID/0*12 WIPE/0*12', DONE),
    (-13, '14:00', 'MAIN', 'SHOW', '仓位没腾出来，改期', 'STAND/0*4', VOID),
    (-9, '09:30', 'MAIN', 'SHOW', '冬季客户日布展', 'TOTE/0*150 CUP/0*30 CUP/1*30 STAND/0*8 SHIRT/1*20 SHIRT/2*20', DONE),
    (-5, '15:50', 'MAIN', 'FRONT', None, 'MASK/0*12 LAN/0*40', DONE),
    (-2, '11:40', 'SHOW', 'MAIN', '撤展先清回一批', 'STAND/0*5 CUP/1*18 SHIRT/1*9 SHIRT/2*7', DONE),
    (0, '11:30', 'SHOW', 'MAIN', '剩余物料清回，等车', 'TOTE/0*70 CUP/0*10', DRAFT),
]
CHECKS = [  # 仓库, 备注, {规格: 盘盈盘亏}
    (-33, '17:00', 'FRONT', '开仓后首次盘点', {'ANCH/0': 2}, DONE), (-25, '17:20', 'MAIN', '月末盘点', {'PEN/0': -4, 'STICK/0': 1}, DONE),
    (-22, '17:10', 'SHOW', '撤展后核对', {}, DONE), (-15, '17:30', 'FRONT', '月中抽盘', {'TAPE/0': -1}, DONE),
    (-11, '16:30', 'MAIN', '人手不够，改到下周', {}, VOID), (-8, '17:00', 'MAIN', '文具、本册抽盘', {'NOTE/1': -2, 'PEN/2': 3}, DONE),
    (-3, '17:15', 'FRONT', '月末盘点', {'BATT/0': -1}, DONE), (0, '11:50', 'MAIN', '年末大盘点，进行中', {}, DRAFT),
]


def money(value):
    return D(str(value)).quantize(D('0.01'))


class Ledger:
    """三个仓库的账。"""

    def __init__(self, kit):
        self.kit = kit
        self.book = kit.Book('wms_')
        self.add = self.book.add
        self.dice = kit.dice('wms')
        self.used = set()
        self.stocks = {}
        self.events = []

    def number(self, prefix, width=8):
        """和页面上的“生成”按钮一样：前缀加随机数字，不重复。"""
        while True:
            text = prefix + ''.join(str(self.dice.randrange(10)) for _ in range(width))
            if text not in self.used:
                self.used.add(text)
                return text

    def master(self):
        at, add = self.kit.when(-45, '10:00'), self.add
        self.houses, categories, brands, self.skus, self.merchants = {}, {}, {}, {}, {}
        for sort, (key, (name, remark)) in enumerate(WAREHOUSES.items(), 1):
            self.houses[key] = add('warehouse', at, code=self.number('W'), name=name, remark=remark, sort=sort)
        for sort, (name, parent, closed) in enumerate(CATEGORIES, 1):
            categories[name] = add('item_category', at, code=self.number('C'), name=name, parent_id=categories[parent]['id'] if parent else 0, sort=sort, status=closed)
        for name in BRANDS:
            brands[name] = add('item_brand', at, code=self.number('B'), name=name)
        for index, (key, (name, category, unit, brand, remark, specs)) in enumerate(ITEMS.items()):
            made = at + dt.timedelta(minutes=5 + index * 3)
            item = add('item', made, 'zhaoheng', code=self.number('I'), name=name, category_id=categories[category]['id'], unit=unit, brand_id=brands[brand]['id'], remark=remark)
            for order, (spec, cost, price, (length, width, height), gross) in enumerate(specs):
                self.skus[f'{key}/{order}'] = add('item_sku', made, 'zhaoheng', name=spec, item_id=item['id'], bar_code=self.number('200', 10), code=self.number('S'), length=length, width=width, height=height,
                                                  gross_weight=gross, net_weight=round(gross * 0.94, 3), cost_price=D(cost), selling_price=D(price), _key=f'{name}（{spec}）')
        for index, (name, kind, level, address, contact, tail, remark) in enumerate(MERCHANTS, 1):
            self.merchants[name] = add('merchant', at + dt.timedelta(minutes=90 + index), 'zhaoheng', code=self.number('M'), name=name, type=kind, level=level, bank_name='松湖示例银行高新支行', bank_account=f'0000 0000 0000 {index:04d}',
                                       address=address, mobile='1990000' + tail, telephone=f'0000-8800{tail}', contact=contact, email=f'partner{index:02d}@example.com', remark=remark)

    # ---------- 单据 ----------

    def lines(self, text, shipping=False):
        """'PEN/0*600 A4/0*40' → [(规格行, 数量, 单价)]；销售出库按销售价，其余按成本价。"""
        found = []
        for part in text.split():
            key, count = part.split('*')
            sku = self.skus[key]
            found.append((sku, D(count), sku['selling_price' if shipping else 'cost_price']))
        return found

    def order(self, table, prefix, at, by, status, lines, sign=1, **fields):
        total = sum(count for _, count, _ in lines)
        amount = sum(money(count * price) for _, count, price in lines)
        row = self.add(table, at, by, no=self.number(f'{prefix}{at:%m%d}', 4), order_time=at, status=status, total_quantity=total, total_price=amount, **fields)
        if status == DONE:  # 开单后过一会儿才点完成
            self.book.touch(row, at + dt.timedelta(minutes=self.dice.randrange(12, 55)), by)
        return row

    def post(self, sku, house, change, price, order, kind, remark=None):
        """过一笔账：改库存，记流水。数量为 0 时只建库存行。"""
        mark = (sku['id'], house['id'])
        at, by = order['update_time'], 'zhaoheng'
        if mark not in self.stocks:
            self.stocks[mark] = self.add('inventory', at, by, sku_id=sku['id'], warehouse_id=house['id'], area_id=0, quantity=D(0), remark=None)
        stock = self.stocks[mark]
        before = stock['quantity']
        self.book.touch(stock, at, by, quantity=before + change)
        lib.check(stock['quantity'] >= 0, f'{at} {order["no"]} 出库后 {sku["_key"]} 在{house["name"]}的库存变成 {stock["quantity"]}')
        self.add('inventory_history', at, by, warehouse_id=house['id'], area_id=0, sku_id=sku['id'], quantity=change, before_quantity=before, after_quantity=stock['quantity'], price=price,
                 total_price=money(change * price), remark=remark, order_id=order['id'], order_no=order['no'], order_type=kind)

    def receipt(self, at, kind, merchant, house, source, remark, text, status):
        house, lines = self.houses[house], self.lines(text)
        order = self.order('receipt_order', 'RK', at, 'zhaoheng', status, lines, type=kind, biz_order_no=source, merchant_id=self.merchants[merchant]['id'] if merchant else None, remark=remark, warehouse_id=house['id'], area_id=0)
        for sku, count, price in lines:
            self.add('receipt_order_detail', at, 'zhaoheng', order_id=order['id'], sku_id=sku['id'], warehouse_id=house['id'], area_id=0, quantity=count, price=price, total_price=money(count * price))
            if status == DONE:
                self.post(sku, house, count, price, order, RECEIPT)

    def shipment(self, at, kind, merchant, house, source, remark, text, status):
        house, lines = self.houses[house], self.lines(text, kind == SELL)
        order = self.order('shipment_order', 'CK', at, 'zhaoheng', status, lines, type=kind, biz_order_no=source, merchant_id=self.merchants[merchant]['id'] if merchant else None, remark=remark, warehouse_id=house['id'], area_id=0)
        for sku, count, price in lines:
            self.add('shipment_order_detail', at, 'zhaoheng', order_id=order['id'], sku_id=sku['id'], warehouse_id=house['id'], area_id=0, quantity=count, price=price, total_price=money(count * price))
            if status == DONE:
                self.post(sku, house, -count, price, order, SHIPMENT)

    def movement(self, at, source, target, remark, text, status):
        source, target, lines = self.houses[source], self.houses[target], self.lines(text)
        order = self.order('movement_order', 'YK', at, 'zhaoheng', status, lines, remark=remark, source_warehouse_id=source['id'], target_warehouse_id=target['id'])
        for sku, count, price in lines:
            self.add('movement_order_detail', at, 'zhaoheng', order_id=order['id'], sku_id=sku['id'], source_warehouse_id=source['id'], target_warehouse_id=target['id'], quantity=count, price=price, total_price=money(count * price))
            if status == DONE:
                self.post(sku, source, -count, price, order, MOVEMENT)
                self.post(sku, target, count, price, order, MOVEMENT)

    def check(self, at, house, remark, gaps, status):
        """盘库：全仓在库规格都盘；差异过账，数量差 = 实盘 - 账面。"""
        house = self.houses[house]
        gaps = {self.skus[key]['id']: D(count) for key, count in gaps.items()}
        rows = [(stock, next(sku for sku in self.skus.values() if sku['id'] == stock['sku_id'])) for (_, place), stock in self.stocks.items() if place == house['id'] and stock['quantity'] > 0]
        lib.check(set(gaps) <= {sku['id'] for _, sku in rows}, f'{at} 盘库的差异规格不在库')
        book = sum(money(stock['quantity'] * sku['cost_price']) for stock, sku in rows)
        real = sum(money((stock['quantity'] + gaps.get(sku['id'], 0)) * sku['cost_price']) for stock, sku in rows)
        order = self.add('check_order', at, 'songhe', no=self.number(f'PK{at:%m%d}', 4), order_time=at, status=status, remark=remark, warehouse_id=house['id'], area_id=0, total_quantity=sum(gaps.values(), D(0)), total_price=book, actual_price=real)
        if status == DONE:
            self.book.touch(order, at + dt.timedelta(minutes=40), 'songhe')
        for stock, sku in rows:
            gap = gaps.get(sku['id'], D(0))
            self.add('check_order_detail', at, 'songhe', order_id=order['id'], sku_id=sku['id'], warehouse_id=house['id'], area_id=0, inventory_id=stock['id'], receipt_time=stock['create_time'], quantity=stock['quantity'],
                     check_quantity=stock['quantity'] + gap, price=sku['cost_price'])
            if status == DONE and gap:
                self.post(sku, house, gap, sku['cost_price'], order, CHECK)

    def play(self):
        for rows, action in ((RECEIPTS, self.receipt), (SHIPMENTS, self.shipment), (MOVEMENTS, self.movement), (CHECKS, self.check)):
            for offset, clock, *rest in rows:
                self.events.append((self.kit.when(offset, clock), len(self.events), action, rest))
        for moment, _, action, rest in sorted(self.events, key=lambda event: event[:2]):
            if moment + dt.timedelta(minutes=60) <= self.kit.NOW:
                action(moment, *rest)


def run(ctx, kit):
    names = kit.tables('wms_')
    if kit.foreign(names, "SELECT id FROM wms_merchant WHERE id = 1 AND bank_account = '0000 0000 0000 0001'"):
        lib.log('仓储：已有别的数据，跳过')
        return
    ledger = Ledger(kit)
    ledger.master()
    ledger.play()
    total = collections.Counter()
    for row in ledger.book.of('inventory_history'):
        total[row['sku_id'], row['warehouse_id']] += row['quantity']
    lib.check(all(total[mark] == stock['quantity'] for mark, stock in ledger.stocks.items()), '库存和流水对不上')
    ledger.book.verify()
    kit.reset(names)
    counts = ledger.book.save()
    kit.reserve(names)
    lib.log(f'仓储：{len(counts)} 张表 {sum(counts.values())} 行，入库 {counts["wms_receipt_order"]}、出库 {counts["wms_shipment_order"]}、'
            f'移库 {counts["wms_movement_order"]}、盘库 {counts["wms_check_order"]}，库存 {counts["wms_inventory"]} 行')
