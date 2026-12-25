"""报表的版面：看板、Excel、Word、PDF、打印模板、UReport。

只拼内容，不读库、不调接口，由 data/report.py 使用。每张报表有两份：

- 完整版：和设计器保存的结构一致，组件、单元格绑定数据集；
- 精简版：不超过 255 个字符，同样能打开。建表脚本把设计内容列建成了 varchar(255)，完整版存不进去，
  先存精简版；列加宽以后重跑，就换成完整版。
"""
import json

COMPANY = '示例科技有限公司'
SHORT = 255  # 精简版的长度上限


def text(value):
    """紧凑的 JSON 文本。"""
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


# ========== 看板 ==========

BACK, PANEL, INK, SOFT, LINE = '#0B1A33', 'rgba(255,255,255,0.05)', '#EAF1FF', '#9DB2D6', 'rgba(157,178,214,0.22)'
COLORS = ('#4C8DFF', '#2CC5B0', '#F5B83D', '#9B87F5', '#EF7A6B', '#5BC0EB', '#8BC66B', '#D7A13B')
STILL = {'entranceType': 'none', 'entranceDuration': 800, 'entranceDelay': 0, 'entranceLoop': False}  # 不用入场动画
NO_CLICK = {'componentLinkage': [], 'clickAction': 'none', 'clickUrl': '', 'clickJumpMode': 'other'}


def font(name, size, color=SOFT, axis=''):
    """设计器里一组文字样式的五个键，例如 legendColor、legendFontSize……"""
    head = (lambda part: name + part) if name else (lambda part: part[0].lower() + part[1:])
    color_key = head('Color') if name else 'fontColor'
    return {color_key + axis: color, head('FontSize') + axis: size, head('FontWeight') + axis: 'normal',
            head('FontStyle') + axis: 'normal', head('FontFamily') + axis: 'sans-serif'}


def frame(legend=True, position=5):
    """各种图表共用的标题、图例、提示框。标题写在面板上，图表自己不显示。"""
    return {
        'background': '', 'isShowTitle': False, 'text': '', **font('text', 20, INK), 'subtext': '', **font('subtext', 14),
        'titleLeft': 'center', 'titleTop': position, 'titleItemGap': 0,
        'isShowLegend': legend, **font('legend', 13), 'legendWidth': 12, 'legendHeight': 12,
        'lateralPosition': 'center', 'longitudinalPosition': 'top', 'layoutFront': 'horizontal',
        'isShowTooltip': True, 'tooltipBackgroundColor': '#13294B', **font('tooltip', 14, INK),
        'tooltipBorderColor': '#13294B', 'tooltipBorderWidth': 0,
        'customColor': [{'color': color} for color in COLORS],
    }


def axes(sideways=False, unit=''):
    """直角坐标系的两条轴。横向柱图的分类在 Y 轴，从上往下排。"""
    result = {}
    for axis in 'XY':
        value_axis = (axis == 'X') == sideways
        result.update({
            f'isShow{axis}': True, f'isShowAxisLabel{axis}': True, f'max{axis}': '', f'min{axis}': '',
            f'position{axis}': 'bottom' if axis == 'X' else 'left', f'offset{axis}': 0, **font('text', 13, SOFT, axis),
            f'textAngle{axis}': 0, f'isShowAxisLine{axis}': not value_axis, f'reversal{axis}': sideways and axis == 'Y',
            f'lineColor{axis}': LINE, f'lineWidth{axis}': 1, f'nameLocation{axis}': 'end', **font('name', 13, SOFT, axis),
            f'isShowSplitLine{axis}': value_axis, f'splitLineColor{axis}': LINE, f'splitLineWidth{axis}': 1,
        })
    return {**result, 'tooltipTrigger': 'axis', 'tooltipAxisPointerType': 'shadow', 'nameX': '', 'textNameY': '' if sideways else unit, 'textRowsBreakAuto': False, 'textRowsNum': '',
            'textIntervalX': '', 'labelWidthY': '', 'scale': False, 'splitNumberY': ''}


def label(size=12, show=True, position='top'):
    return {'isShow': show, 'percentSign': False, 'fontPosition': position, 'fontDistance': 6, **font('', size, INK)}


def margins(left=16, right=30, top=46, bottom=12):
    return {'marginLeft': left, 'marginRight': right, 'marginTop': top, 'marginBottom': bottom}


def bind(kind, code, params=None, **roles):
    """组件绑定数据集：roles 是「字段 = 用途」，用途见设计器的图表属性字典。"""
    return {'dataType': 'dynamicData', 'refreshTime': 600000, 'staticData': [],
            'dynamicData': {'setCode': code, 'chartType': kind, 'chartProperties': roles, 'contextData': params or {}}}


class Board:
    """一张 1920 × 1080 的看板：顶部标题，一行指标，下面两行三列面板。"""

    LEFT, GAP, CELL = 30, 24, 604
    ROWS = {1: (262, 380), 2: (666, 384)}

    def __init__(self, title, unit):
        self.title, self.widgets = title, []
        self.shape((0, 96, 1920, 2), 'rgba(76,141,255,0.45)')
        self.words((560, 20, 800, 60), title, 38, INK, 'center', 'bold')
        self.words((30, 30, 420, 44), unit, 20, SOFT, 'left')
        self.put('widget-time', (1500, 30, 390, 44), layerName='当前时间', timeFormat='yyyy-MM-dd hh:mm:ss', letterSpacing='0',
                 fontSize='22', color=SOFT, background='', fontWeight='normal', textAlign='right')

    def put(self, kind, box, data=None, **setup):
        left, top, width, height = box
        number = len(self.widgets) + 1
        self.widgets.append({'type': kind, 'value': {
            'setup': {**setup, **STILL, 'widgetId': f'w{number}', 'widgetCode': kind}, 'data': data or {},
            'position': {'width': width, 'height': height, 'left': left, 'top': top, 'zIndex': 100}}})

    def shape(self, box, fill, radius=0):
        self.put('widget-shape', box, layerName='底框', shapeType='rect', lineStyle='solid', strokeColor=fill, strokeWidth=0,
                 fillColor=fill, borderRadius=radius, arrowBoth=False, rotate=0)

    def words(self, box, value, size, color=INK, align='left', weight='normal', height=None, several=False):
        self.put('widget-text', box, {'dataType': 'staticData', 'refreshTime': 600000, 'staticData': '', 'dynamicData': ''},
                 layerName=value.split('\n')[0][:12], text=value, joinText='', fontSize=str(size), color=color, letterSpacing='0',
                 background='rgba(0,0,0,0)', fontWeight=weight, textAlign=align, lineHeight=str(height or box[3]), borderWidth='0',
                 borderColor='rgba(255,255,255,0)', borderStyle='solid', borderRadius='0', whiteSpace=several, useCondition=False,
                 conditionOperator='=', conditionValue='', conditionTextColor='#EF7A6B', conditionBgColor='rgba(255,255,255,0)',
                 conditionFontWeight='bold', conditionFontStyle='normal')

    def figures(self, code, items):
        """一行指标：items 是 (字段, 名称, 单位, 小数位)。"""
        width = (1920 - 2 * self.LEFT - self.GAP * (len(items) - 1)) // len(items)
        for index, (field, name, unit, decimals) in enumerate(items):
            left = self.LEFT + index * (width + self.GAP)
            self.shape((left, 118, width, 120), PANEL, 10)
            self.words((left + 24, 130, width - 48, 32), f'{name}（{unit}）', 18, SOFT)
            self.put('widget-flip-number', (left + 24, 164, width - 48, 64), bind('widget-text', code, **{field: 'text'}),
                     layerName=name, prefix='', suffix='', decimals=decimals, thousands=True, fontSize=42, color=INK,
                     fontWeight='bold', textAlign='left', cardBackground='rgba(76,141,255,0.18)', background='rgba(0,0,0,0)')

    def panel(self, row, column, name, span=1):
        """面板底框和标题，返回图表可用的位置。"""
        top, height = self.ROWS[row]
        left = self.LEFT + (column - 1) * (self.CELL + self.GAP)
        width = self.CELL * span + self.GAP * (span - 1)
        self.shape((left, top, width, height), PANEL, 10)
        self.shape((left + 20, top + 20, 4, 20), COLORS[0], 2)
        self.words((left + 34, top + 14, width - 60, 32), name, 19, INK, weight='bold')
        return left + 14, top + 52, width - 28, height - 64

    def line(self, box, code, names, **roles):
        self.put('widget-linechart', box, bind('widget-linechart', code, **roles), layerName='折线图', **frame(), **axes(),
                 **label(12, len(names) == 1), **margins(), **NO_CLICK, legendName='|'.join(names), markPoint=True, pointSize=7,
                 symbol='circle', smoothCurve=True, lineWidth=3, area=True, areaThickness=16)

    def bar(self, box, code, names, sideways=False, stacked=False, width=18, params=None, wrap=0, **roles):
        """names 是各系列的图例；wrap 大于 0 时，分类名每几个字换一行。"""
        several = len(names) > 1
        self.put('widget-barchart', box, bind('widget-barchart', code, params, **roles), layerName='柱状图', **frame(several),
                 **{**axes(sideways), **({'textRowsBreakAuto': True, 'textRowsNum': wrap} if wrap else {})},
                 **label(13, not stacked, 'right' if sideways else 'top'), verticalShow=sideways,
                 **margins(right=60 if sideways else 30, top=46 if several else 24),
                 **NO_CLICK, legendName='|'.join(names), maxWidth=width, radius=4, barGap=10, minHeight=0,
                 stackStyle='upDown' if stacked else 'leftRight', isShowBackground=False,
                 backgroundStyleColor='rgba(180, 180, 180, 0.2)', backgroundStyleBorderColor='#000', backgroundStyleBorderWidth=0,
                 backgroundStyleBorderType='dashed', backgroundStyleShadowBlur=0, backgroundStyleShadowColor='rgba(0, 0, 0, 0)',
                 backgroundStyleOpacity=100, colorStyle='same', valueColor='')

    def pie(self, box, code, name, value):
        self.put('widget-piechart', box, bind('widget-piechart', code, **{name: 'name', value: 'value'}), layerName='饼图', **frame(),
                 innerNumber=42, outerNumber=68, clockwise=True, startAngle=90, minAngle=0, minShowLabelAngle=0, borderRadius=4,
                 isShowEmphasisLabel=True, emphasisLabelFontSize=18, emphasisLabelFontColor='', emphasisLabelFontWeight='bold',
                 emphasisLabelFontStyle='normal', emphasisLabelFontFamily='sans-serif', borderColor=BACK, borderWidth=2,
                 borderType='solid', shadowBlur=0, shadowColor='rgba(0, 0, 0, 0)', isShow=True, numberValue=True, percentage=True,
                 percentPrecision=1, position='outside', padding=0, rotate=0, **font('', 13, SOFT), isShowLabelLine=True,
                 labelLineSmooth=False, labelLineLength=10, labelLineLength2=12, lineStyleColor='', lineStyleWidth=1,
                 lineStyleType='solid', left=0, right=0, top=20, bottom=0, **NO_CLICK)

    def gauge(self, box, code, field):
        look = frame(position=0)
        shown = {key: value for key, value in look.items() if key[:4] in ('back', 'isSh', 'text', 'subt', 'titl')
                 and key not in ('isShowLegend', 'isShowTooltip')}
        zones = {'30': '239, 122, 107', '70': '245, 184, 61', '100': '44, 197, 176'}
        self.put('widget-gauge', box, bind('widget-text', code, **{field: 'text'}), layerName='仪表盘', **shown, clockwise=True,
                 startAngle=225, endAngle=-45, minValue=0, maxValue=100, ringShow=True, pieWeight=14, tickShow=True, tickDistance=5,
                 tickSplitNumber=5, tickLength=8, tickWidth=1, tickType='solid', splitShow=True, splitDistance=8, splitLength=12,
                 splitWidth=3, splitType='solid', isShow=True, percentage=True, **font('detail', 32, INK), labelShow=True,
                 labelDistance=14, **font('label', 13),
                 **{f'color{zone}p{step}': f'rgba({color},{alpha})' for zone, color in zones.items() for step, alpha in (('0', 0.15), ('5', 0.6), ('10', 1))})

    def table(self, box, code, columns, lines=6, params=None, rows=None):
        """columns 是 (标题, 字段, 宽度百分比)。给了 rows 就用固定内容。"""
        data = bind('widget-table', code, params) if rows is None else {
            'dataType': 'staticData', 'refreshTime': 30000, 'staticData': rows, 'dynamicData': ''}
        self.put('widget-table', box, data, layerName='表格', showExportButton=False, vis=str(lines), visFitHeight=False, rowHeight='42',
                 tableBgColor='', isLine=False, borderWidth=1, borderColor=LINE, isHeader=True, textAlignHeader='left', fontSizeHeader='15',
                 headColor=SOFT, headTextFontWeight='normal', headTextFontStyle='normal', headTextFontFamily='sans-serif',
                 headBackColor='rgba(76,141,255,0.16)', textAlignBody='left', bodyTextWrap=False, fontSizeBody='15', bodyColor=INK,
                 bodyTextFontWeight='normal', bodyTextFontStyle='normal', bodyTextFontFamily='sans-serif', oldColor='rgba(255,255,255,0.02)',
                 eventColor='rgba(255,255,255,0.06)', isRoll=True, effect='topLoop', smoothSpeed=30, rollPauseOnHover=True, rollFillShort=False,
                 interTime=4000, delayTime=600, scroll=1, rollEndAction='none', treeIdKey='', treeParentKey='', treeIndent=16, treeExpandDepth=-1,
                 pageEnabled=False, pageSize=10, dynamicAddTable=[{'name': name, 'key': key, 'width': f'{width}%'} for name, key, width in columns])

    def content(self):
        return text({'dashboard': {'title': self.title, 'width': 1920, 'height': 1080, 'backgroundColor': BACK, 'backgroundImageUrl': '',
                                   'refreshSeconds': None, 'fitMode': 'contain'}, 'widgets': self.widgets})


def workshop():
    board = Board('车间生产看板', '硬件试制车间')
    board.figures('mes_kpi', [('qty', '本月报工数', '件', 0), ('rate', '本月合格率', '%', 1), ('doing', '在制工单', '张', 0), ('checks', '本月检验单', '份', 0)])
    board.line(board.panel(1, 1, '近期日报工数（件）', 2), 'mes_output', ['报工数'], day='xAxis', qty='line')
    board.pie(board.panel(1, 3, '工单状态'), 'mes_state', 'name', 'value')
    board.table(board.panel(2, 1, '在制工单进度', 2), 'mes_order',
                [('工单号', 'code', 20), ('产品', 'product', 28), ('计划数', 'plan', 13), ('已完成', 'done', 13), ('进度', 'progress', 12), ('要求完成', 'due', 14)])
    board.bar(board.panel(2, 3, '各工序本月报工数（件）'), 'mes_process', ['报工数'], sideways=True, name='xAxis', qty='bar')
    return board.content()


def warehouse():
    board = Board('仓储作业看板', '仓储物流')
    board.figures('wms_kpi', [('qty', '库存总数量', '件', 0), ('kinds', '在库规格', '种', 0), ('in_qty', '本月入库', '件', 0), ('out_qty', '本月出库', '件', 0)])
    board.bar(board.panel(1, 1, '近期每日出入库数量（件）', 2), 'wms_flow', ['入库', '出库'], day='xAxis', in_qty='bar', out_qty='bar')
    board.pie(board.panel(1, 3, '各仓库存占比'), 'wms_share', 'name', 'value')
    board.table(board.panel(2, 1, '近期出库单', 2), 'wms_ship',
                [('单号', 'no', 24), ('时间', 'time', 18), ('仓库', 'warehouse', 18), ('数量', 'qty', 12), ('业务单号', 'biz', 28)])
    board.bar(board.panel(2, 3, '库存数量前八的物料（件）'), 'wms_top', ['库存数量'], sideways=True, name='xAxis', qty='bar')
    return board.content()


def devices():
    board = Board('楼宇设备监控大屏', '设备物联')
    board.figures('iot_kpi', [('total', '接入设备', '台', 0), ('online', '在线设备', '台', 0), ('alerts', '近三十天告警', '条', 0), ('waiting', '待处理告警', '条', 0)])
    board.gauge(board.panel(1, 1, '设备在线率'), 'iot_kpi', 'rate')
    board.bar(board.panel(1, 2, '各产品设备数（台）', 2), 'iot_device', ['在线', '离线', '未激活'], stacked=True, width=34,
              name='xAxis', online='bar', offline='bar', inactive='bar')
    board.table(board.panel(2, 1, '最近告警', 2), 'iot_alert',
                [('时间', 'time', 17), ('设备', 'device', 25), ('告警', 'name', 28), ('级别', 'level', 12), ('处理情况', 'status', 18)])
    board.pie(board.panel(2, 3, '设备状态'), 'iot_state', 'name', 'value')
    return board.content()


def sales():
    board = Board('销售经营看板', '经营分析')
    board.figures('erp_kpi', [('month', '本月订单额', '元', 0), ('orders', '本月订单', '张', 0), ('year', '今年累计订单额', '元', 0), ('average', '本月平均每单', '元', 0)])
    board.bar(board.panel(1, 1, '月度订单额（万元）', 2), 'erp_month', ['订单额'], width=30, month='xAxis', wan='bar')
    board.pie(board.panel(1, 3, '今年订单额按品类'), 'erp_category', 'name', 'value')
    board.table(board.panel(2, 1, '最新订单', 2), 'erp_order',
                [('订单号', 'no', 26), ('日期', 'day', 14), ('客户', 'customer', 32), ('数量', 'count', 10), ('金额（元）', 'amount', 18)])
    board.bar(board.panel(2, 3, '客户订单额排行（万元）'), 'erp_customer', ['订单额'], sideways=True, name='xAxis', wan='bar')
    return board.content()


def shop():
    board = Board('商城商品看板', '商城运营')
    size = {'size': '20'}
    board.ROWS = {1: (118, 454), 2: (596, 454)}
    board.bar(board.panel(1, 1, '累计销量（件）', 2), 'mall_goods', ['累计销量'], width=26, params=size, wrap=5, name='xAxis', sales='bar')
    board.bar(board.panel(2, 1, '可售库存（件）', 2), 'mall_goods', ['可售库存'], width=26, params=size, wrap=5, name='xAxis', stock='bar')
    board.ROWS = {1: (118, 932)}
    board.table(board.panel(1, 3, '在售商品'), 'mall_goods', [('商品', 'name', 46), ('售价', 'price', 18), ('库存', 'stock', 18), ('销量', 'sales', 18)], 19, size)
    return board.content()


def lobby():
    board = Board('前台信息屏', COMPANY)
    board.words((130, 190, 1660, 120), '欢迎来访', 76, INK, 'center', 'bold')
    board.words((130, 330, 1660, 50), '请先在前台登记，领取访客证后由接待人陪同进入办公区', 28, SOFT, 'center')
    board.table((130, 440, 800, 420), '', [('楼层', 'floor', 20), ('区域', 'area', 80)], 7, rows=[
        {'floor': '一层', 'area': '前台、展厅、访客休息区'}, {'floor': '二层', 'area': '培训教室、多功能厅'},
        {'floor': '三层', 'area': '市场部、销售部、客户成功部'}, {'floor': '四层', 'area': '产品设计部、测试组'},
        {'floor': '五层', 'area': '后端组、前端组、机房'}, {'floor': '六层', 'area': '人事行政部、财务部、会议区'}])
    board.words((990, 440, 800, 420), '访客须知\n1. 访客证请佩戴在胸前，离开时交还前台\n2. 办公区内请勿拍照、录像\n3. 展厅开放时间：工作日 9:30 至 17:30\n'
                                      '4. 访客网络名称和密码请向前台索取\n5. 如遇紧急情况，请走楼层两侧的安全通道', 24, INK, 'left', height=62, several=True)
    board.put('widget-marquee', (0, 1000, 1920, 56), {'dataType': 'staticData', 'refreshTime': 600000, 'staticData': '', 'dynamicData': ''},
              layerName='滚动通知', text='会议室请提前在系统中预约；离开时请关闭灯光和空调。', joinText='', fontSize='22', color=INK, letterSpacing='0',
              background='rgba(76,141,255,0.18)', fontWeight='normal')
    return board.content()


def small_board(*lines):
    """精简版看板：一段多行文字，放不下时从后面去掉几行。"""
    content = text({'dashboard': {'width': 960, 'height': 540, 'backgroundColor': '#123'}, 'widgets': [{'type': 'widget-text', 'value': {
        'setup': {'text': '\n'.join(lines), 'fontSize': 44, 'color': '#fff', 'whiteSpace': 1}, 'position': {'width': 960, 'height': 400, 'top': 90}}}]})
    return content if len(content) <= SHORT else small_board(*lines[:-1])


# ========== Excel ==========

THIN = {'s': 1, 'cl': {'rgb': '#C9D3E0'}}
GRID = {side: THIN for side in 'tblr'}
EXCEL_STYLES = {
    'title': {'ff': 'Arial', 'fs': 16, 'bl': 1, 'ht': 2, 'vt': 2, 'cl': {'rgb': '#1F2A3D'}},
    'note': {'fs': 10, 'ht': 1, 'vt': 2, 'cl': {'rgb': '#66738A'}},
    'head': {'fs': 11, 'bl': 1, 'ht': 2, 'vt': 2, 'bg': {'rgb': '#E8EEF8'}, 'bd': GRID},
    'cell': {'fs': 11, 'ht': 1, 'vt': 2, 'bd': GRID},
    'middle': {'fs': 11, 'ht': 2, 'vt': 2, 'bd': GRID},
    'count': {'fs': 11, 'ht': 3, 'vt': 2, 'bd': GRID, 'n': {'pattern': '#,##0'}},
    'money': {'fs': 11, 'ht': 3, 'vt': 2, 'bd': GRID, 'n': {'pattern': '#,##0.00'}},
    'total': {'fs': 11, 'bl': 1, 'ht': 2, 'vt': 2, 'bg': {'rgb': '#F5F7FB'}, 'bd': GRID},
    'total_count': {'fs': 11, 'bl': 1, 'ht': 3, 'vt': 2, 'bg': {'rgb': '#F5F7FB'}, 'bd': GRID, 'n': {'pattern': '#,##0'}},
    'total_money': {'fs': 11, 'bl': 1, 'ht': 3, 'vt': 2, 'bg': {'rgb': '#F5F7FB'}, 'bd': GRID, 'n': {'pattern': '#,##0.00'}},
}


def excel(name, title, note, code, columns, total_after=1, landscape=False):
    """一张明细表：标题、说明、表头、一行向下扩展的明细、合计。

    columns 是 (表头, 字段, 列宽, 样式, 是否合计)，total_after 是合计行前面合并的列数。
    """
    last = len(columns) - 1
    letter = [chr(ord('A') + index) for index in range(len(columns))]
    row = lambda items: {str(index): value for index, value in enumerate(items)}
    fill = lambda first, style: row([first] + [{'s': style}] * last)
    total = []
    for index, (_, _, _, style, summed) in enumerate(columns):
        if summed:
            total.append({'v': 0, 't': 2, 'f': f'=SUM({letter[index]}4:{letter[index]}4)', 's': 'total_money' if style == 'money' else 'total_count'})
        else:
            total.append({'v': '合计', 't': 1, 's': 'total'} if index == 0 else {'s': 'total'})
    sheet = {
        'id': 'sheet1', 'name': name, 'tabColor': '', 'hidden': 0, 'rowCount': 60, 'columnCount': max(12, len(columns) + 2),
        'zoomRatio': 1, 'freeze': {'startRow': 3, 'startColumn': -1, 'ySplit': 3, 'xSplit': 0}, 'defaultColumnWidth': 88, 'defaultRowHeight': 24,
        'cellData': {
            '0': fill({'v': title, 't': 1, 's': 'title'}, 'title'),
            '1': fill({'v': note, 't': 1, 's': 'note'}, 'note'),
            '2': row([{'v': head, 't': 1, 's': 'head'} for head, *_ in columns]),
            '3': row([{'v': '#{%s.%s}' % (code, field), 't': 1, 's': style} for _, field, _, style, _ in columns]),
            '4': row(total),
        },
        'mergeData': [{'startRow': 0, 'endRow': 0, 'startColumn': 0, 'endColumn': last}, {'startRow': 1, 'endRow': 1, 'startColumn': 0, 'endColumn': last}]
        + ([{'startRow': 4, 'endRow': 4, 'startColumn': 0, 'endColumn': total_after - 1}] if total_after > 1 else []),
        'rowData': {'0': {'h': 40}, '1': {'h': 26}, '2': {'h': 28}}, 'columnData': {str(index): {'w': width} for index, (_, _, width, _, _) in enumerate(columns)},
        'showGridlines': 0, 'rowHeader': {'width': 46, 'hidden': 0}, 'columnHeader': {'height': 20, 'hidden': 0}, 'rightToLeft': 0,
    }
    view = {'pagination': {'enabled': True, 'sheetId': 'sheet1', 'headerRows': 3, 'pageSize': 20}, **({'pageOrientation': 'landscape'} if landscape else {})}
    return text({'id': code, 'name': name, 'appVersion': '1.7.0', 'locale': 'zhCN', 'styles': EXCEL_STYLES, 'sheetOrder': ['sheet1'],
                 'sheets': {'sheet1': sheet}, 'resources': [], 'custom': {'ajFormat': {'type': 'univer', 'version': 1}, 'ajViewConfig': view}})


def small_excel(name, code, *columns):
    """精简版 Excel：一行表头、一行明细。columns 是 (表头, 字段)。"""
    row = lambda items: {str(index): {'v': value} for index, value in enumerate(items)}
    return text({'custom': {'ajFormat': {'type': 'univer', 'version': 1}}, 'sheetOrder': ['a'], 'sheets': {'a': {'id': 'a', 'name': name, 'cellData': {
        '0': row([head for head, _ in columns]), '1': row(['#{%s.%s}' % (code, field) for _, field in columns])}}}})


# ========== Word ==========

class Word:
    """Word 报表：正文是一串字符加上各种标记，表格用控制字符表示。"""

    def __init__(self, title):
        self.title, self.stream = title, ''
        self.paragraphs, self.runs, self.sections, self.tables, self.source, self.loops = [], [], [], [], {}, {}

    def write(self, value, size=11, bold=False, color='#1F2A3D', align=1, before=0, after=6, indent=0):
        """一个段落。align：1 靠左，2 居中，3 靠右；indent 是首行缩进，单位为磅。"""
        start = len(self.stream)
        self.stream += value + '\r'
        if value:
            self.runs.append({'st': start, 'ed': start + len(value), 'ts': {'fs': size, 'bl': int(bold), 'cl': {'rgb': color}}})
        style = {'horizontalAlign': align, 'lineSpacing': 1.5, 'spacingRule': 0, 'spaceAbove': {'v': before}, 'spaceBelow': {'v': after}}
        if indent:
            style['indentFirstLine'] = {'v': indent}
        self.paragraphs.append({'startIndex': len(self.stream) - 1, 'paragraphId': f'p_{len(self.paragraphs) + 1}', 'paragraphStyle': style})
        return self

    def _section(self):
        self.stream += '\n'
        self.sections.append({'startIndex': len(self.stream) - 1, 'sectionId': f's_{len(self.sections) + 1}'})

    def table(self, code, columns):
        """表头加一行明细，明细按数据集的行数重复。columns 是 (表头, 字段, 宽度, 对齐)。"""
        name, start = f'table_{len(self.tables) + 1}', len(self.stream)
        line = {'color': {'rgb': '#C9D3E0'}, 'width': {'v': 1, 'u': 0}, 'dashStyle': 1}
        edges = {f'border{side}': line for side in ('Top', 'Bottom', 'Left', 'Right')}
        margin = {side: {'v': value, 'u': 0} for side, value in (('start', 6), ('end', 6), ('top', 3), ('bottom', 3))}
        rows = []
        self.stream += '\x1a'
        for index, values in enumerate(([head for head, *_ in columns], ['#{%s.%s}' % (code, field) for _, field, _, _ in columns])):
            self.stream += '\x1b'
            for value, (_, _, _, align) in zip(values, columns):
                self.stream += '\x1c'
                self.write(value, 9, index == 0, align=2 if index == 0 else align, after=0)
                self.paragraphs[-1]['paragraphStyle']['lineSpacing'] = 1.2
                self._section()
                self.stream += '\x1d'
            self.stream += '\x0e'
            rows.append({'tableCells': [{'rowSpan': 1, 'columnSpan': 1, 'margin': margin, 'vAlign': 3, **edges,
                                         **({'backgroundColor': {'rgb': '#E8EEF8'}} if index == 0 else {})} for _ in columns],
                         'trHeight': {'val': {'v': 24, 'u': 0}, 'hRule': 1}, 'isFirstRow': int(index == 0), 'repeatHeaderRow': int(index == 0)})
        self.stream += '\x0f'
        self.tables.append({'tableId': name, 'startIndex': start, 'endIndex': len(self.stream)})
        self.source[name] = {
            'tableId': name, 'tableRows': rows, 'tableColumns': [{'size': {'type': 1, 'width': {'v': width, 'u': 0}}} for _, _, width, _ in columns],
            'align': 0, 'indent': {'v': 0, 'u': 0}, 'textWrap': 0, 'layout': 1,
            'position': {'positionH': {'relativeFrom': 0, 'posOffset': 0}, 'positionV': {'relativeFrom': 0, 'posOffset': 0}},
            'dist': {'distT': 0, 'distB': 0, 'distL': 0, 'distR': 0}, 'size': {'type': 1, 'width': {'v': sum(column[2] for column in columns), 'u': 0}}}
        self.loops[f'{name}:1'] = {'tableId': name, 'rowIndex': 1, 'listKey': code, 'repeatHeaderRow': True, 'emptyStrategy': 'placeholder',
                                   'emptyPlaceholderText': '暂无数据'}
        return self

    def content(self, code):
        self._section()
        resource = 'YUDAO_DOCS_TEMPLATE_RESOURCE'  # 设计器识别明细行用的资源名，不能改
        return text({
            'id': code, 'title': self.title, 'tableSource': self.source,
            'body': {'dataStream': self.stream, 'paragraphs': self.paragraphs, 'textRuns': self.runs, 'sectionBreaks': self.sections,
                     'tables': self.tables, 'customRanges': [], 'customBlocks': []},
            'documentStyle': {'pageSize': {'width': 595.28, 'height': 841.89}, 'marginTop': 64, 'marginBottom': 56, 'marginLeft': 64, 'marginRight': 64},
            'resources': [{'id': resource, 'name': resource, 'data': text({'tableRowLoops': self.loops})}]})


def month_report():
    word = Word('车间生产月报')
    word.write('车间生产月报', 20, True, align=2, after=4)
    word.write('编制部门：硬件试制车间　　统计区间：#{mes_kpi.period}', 10, color='#66738A', align=2, after=16)
    word.write('一、产量与质量', 13, True, before=6)
    word.write('本月累计报工 #{mes_kpi.qty} 件，合格 #{mes_kpi.ok} 件，不良 #{mes_kpi.ng} 件，合格率 #{mes_kpi.rate}%。'
               '期间完成检验单 #{mes_kpi.checks} 份，目前在制工单 #{mes_kpi.doing} 张。', indent=22)
    word.write('二、在制工单进度', 13, True, before=6)
    word.table('mes_order', [('工单号', 'code', 112, 1), ('产品', 'product', 124, 1), ('计划数', 'plan', 48, 3), ('已完成', 'done', 48, 3),
                             ('进度', 'progress', 46, 2), ('要求完成', 'due', 89, 2)])
    word.write('三、需要协调的事项', 13, True, before=12)
    for index, line in enumerate(('进度低于八成的工单，由班组长在次日晨会上说明原因和补救安排。', '不良品当天评审，返工工时单独登记，不计入计划产量。',
                                  '来料检验未放行的物料不得上线，缺料由仓库在前一天下午四点前预警。')):
        word.write(f'{index + 1}. {line}', indent=22)
    word.write('编制：＿＿＿＿＿＿　　审核：＿＿＿＿＿＿　　日期：＿＿＿＿＿＿', 10, color='#66738A', align=3, before=24)
    return word.content('doc_mes_month')


def alert_notice():
    word = Word('设备告警处理通知')
    word.write('设备告警处理通知', 20, True, align=2, after=4)
    word.write('发出部门：设备物联小组　　统计日期：#{iot_kpi.day}', 10, color='#66738A', align=2, after=16)
    word.write('各部门：', after=2)
    word.write('近三十天共收到设备告警 #{iot_kpi.alerts} 条，其中 #{iot_kpi.waiting} 条还没有处理。当前接入设备 #{iot_kpi.total} 台，'
               '在线 #{iot_kpi.online} 台，在线率 #{iot_kpi.rate}%。最近的告警如下，请设备所在部门在两个工作日内处理并回填结果。', indent=22)
    word.table('iot_alert', [('时间', 'time', 76, 1), ('设备', 'device', 128, 1), ('告警', 'name', 136, 1), ('级别', 'level', 48, 2), ('处理情况', 'status', 79, 2)])
    word.write('处理时先确认现场情况，再在告警记录里填写原因和措施；同一设备一周内告警三次以上的，请提交维修申请。', indent=22, before=12)
    word.write('联系人：前台服务台　　分机：8001', 10, color='#66738A', before=6)
    return word.content('doc_iot_notice')


def small_word(value):
    """精简版 Word：一个段落。"""
    return text({'id': 'd', 'body': {'dataStream': value + '\r\n', 'paragraphs': [{'startIndex': len(value)}], 'sectionBreaks': [{'startIndex': len(value) + 1}]},
                 'documentStyle': {}})


# ========== PDF ==========

class Pdf:
    """PDF 报表：页面上按坐标摆元素，单位为磅。"""

    def __init__(self, name, width=595.28, height=841.89):
        self.name, self.width, self.height, self.elements = name, width, height, {}

    def add(self, kind, box, **fields):
        left, top, width, height = box
        number = f'e{len(self.elements) + 1}'
        self.elements[number] = {'id': number, 'pageId': 'page1', 'type': kind, 'transform': {'left': left, 'top': top, 'width': width, 'height': height, 'angle': 0},
                                 'locked': False, 'hidden': False, **fields}
        return self

    def write(self, box, value, size=11, bold=False, align='left', color='#1F2A3D'):
        return self.add('text', box, content=value, style={'fontSize': size, 'fontWeight': 'bold' if bold else 'normal', 'color': color, 'textAlign': align,
                                                           'verticalAlign': 'middle', 'lineHeight': 1.4, 'padding': 2})

    def line(self, left, top, width, color='#8A97AD', thick=0.8):
        return self.add('line', (left, top, width, 4), strokeColor=color, strokeWidth=thick)

    def rect(self, box, color='#1F4FBF', thick=1.2):
        return self.add('shape', box, shapeType='rect', strokeColor=color, strokeWidth=thick)

    def table(self, box, code, columns, row_height=24):
        """columns 是 (表头, 字段, 宽度比例, 对齐)；字段为空的列留给手写。"""
        return self.add('table', box, bindingField=code, rows=[], showHead=True, repeatHeader=True, headerHeight=26, rowHeight=row_height,
                        borderColor='#C9D3E0', borderWidth=0.75, zebraStripeColor='#F8FAFD',
                        columns=[{'id': f'c{index}', 'header': head, 'field': field, 'widthRatio': ratio, 'align': align}
                                 for index, (head, field, ratio, align) in enumerate(columns)],
                        headerStyle={'fontSize': 10, 'fontWeight': 'bold', 'backgroundColor': '#E8EEF8', 'color': '#1F2A3D', 'textAlign': 'center'},
                        bodyStyle={'fontSize': 9, 'color': '#1F2A3D'})

    def content(self, code):
        size = {'width': self.width, 'height': self.height, 'preset': 'CUSTOM'}
        return text({'schema': 'univer-pdf-unit', 'schemaVersion': 1, 'id': code, 'rev': 1, 'name': self.name,
                     'document': {'pageSize': size, 'margins': [36, 36, 36, 36], 'pageOrder': ['page1'],
                                  'pages': {'page1': {'id': 'page1', 'title': 'Page 1', 'pageSize': size, 'backgroundColor': '#ffffff'}}},
                     'editState': {'elementsByPage': {'page1': self.elements}, 'elementOrderByPage': {'page1': list(self.elements)}},
                     'resourceBindings': {}, 'metadata': {}})


def certificate():
    pdf = Pdf('产品出厂合格证', 595.28, 419.53)
    pdf.rect((24, 24, 547, 371)).rect((30, 30, 535, 359), '#A9BFEF', 0.6)
    pdf.write((60, 48, 475, 40), '产品出厂合格证', 24, True, 'center', '#1F4FBF').write((60, 88, 475, 20), COMPANY, 11, align='center', color='#66738A')
    for index, (name, value) in enumerate((('产品名称', '#{prt_device.product}'), ('产品型号', '#{prt_device.model}'), ('序列号', '#{prt_device.serial}'),
                                           ('检验依据', '企业内控标准 SL-QC-012'), ('检验日期', '#{prt_device.day}'))):
        top = 128 + index * 34
        pdf.write((92, top, 90, 26), name, 12, color='#66738A').write((188, top, 320, 26), value, 13, True).line(188, top + 26, 320)
    pdf.write((92, 306, 420, 24), '本产品经检验符合标准要求，准予出厂。', 12)
    pdf.write((92, 340, 220, 24), '检验员：＿＿＿＿＿＿', 12).write((320, 340, 190, 24), '（质检专用章）', 12, align='right', color='#66738A')
    return pdf.content('pdf_certificate')


def stock_check():
    pdf = Pdf('库存盘点表')
    pdf.write((40, 36, 515, 34), '库存盘点表', 20, True, 'center')
    pdf.write((40, 74, 330, 20), '盘点仓库：全部　　账面数据截止：#{wms_kpi.day}', 10, color='#66738A')
    pdf.write((375, 74, 180, 20), '盘点人：＿＿＿＿＿＿', 10, align='right', color='#66738A')
    pdf.table((40, 100, 515, 680), 'wms_stock', [('物料编码', 'code', 1.5, 'left'), ('物料名称', 'name', 2.2, 'left'), ('规格', 'spec', 1.7, 'left'),
                                               ('仓库', 'warehouse', 1.2, 'left'), ('单位', 'unit', 0.7, 'center'), ('账面数', 'qty', 0.9, 'right'),
                                               ('实盘数', '', 0.9, 'right'), ('差异', '', 0.8, 'right')])
    pdf.write((40, 796, 515, 18), '第 {{page}} 页，共 {{totalPages}} 页', 9, align='center', color='#66738A')
    return pdf.content('pdf_stock_check')


def small_pdf(name):
    """精简版 PDF：只放得下四个字的标题。页面尺寸、元素顺序、坐标缺一个，浏览器都生成不了。"""
    return text({'schema': 'univer-pdf-unit', 'document': {'pageSize': {'width': 595, 'height': 842}, 'pageOrder': ['p'], 'pages': {'p': {}}}, 'editState': {
        'elementsByPage': {'p': {'a': {'type': 'text', 'transform': {'left': 9, 'top': 60}, 'content': name}}}, 'elementOrderByPage': {'p': ['a']}}})


# ========== 打印模板 ==========

class Print:
    """打印模板：纸张按毫米，元素坐标按磅。"""

    def __init__(self, width, height, page_number=False):
        self.width, self.height, self.page_number, self.elements = width, height, page_number, []

    def add(self, kind, box, **options):
        left, top, width, height = box
        self.elements.append({'options': {'left': left, 'top': top, 'width': width, 'height': height, **options}, 'printElementType': {'type': kind}})
        return self

    def field(self, box, field, sample='', size=10, title='', bold=False, align='left', **options):
        named = {'title': title} if title else {'title': sample, 'hideTitle': True}
        return self.add('text', box, field=field, testData=sample, **named, fontSize=size, fontWeight='bold' if bold else 'normal', textAlign=align,
                        textContentVerticalAlign='middle', **options)

    def words(self, box, value, size=10, bold=False, align='left', **options):
        return self.add('text', box, title=value, fontSize=size, fontWeight='bold' if bold else 'normal', textAlign=align,
                        textContentVerticalAlign='middle', **options)

    def code(self, box, field, sample, kind='barcode'):
        more = {'barcodeMode': 'CODE128', 'barTextMode': 'text'} if kind == 'barcode' else {'qrCodeLevel': 1}
        return self.add('text', box, field=field, testData=sample, title=sample, hideTitle=True, textType=kind, fontSize=9, textAlign='center', **more)

    def line(self, left, top, width):
        return self.add('hline', (left, top, width, 1), borderWidth=0.75)

    def table(self, box, columns, size=9):
        """columns 是 (表头, 字段, 宽度, 对齐)，绑定数据集的全部行。"""
        return self.add('table', box, field='_rows', fontSize=size, tableHeaderRepeat='page', tableHeaderFontWeight='bold', tableBodyRowHeight=22,
                        tableHeaderRowHeight=24, columns=[[{'title': head, 'field': field, 'width': width, 'align': align, 'halign': 'center', 'colspan': 1,
                                                            'rowspan': 1, 'checked': True, 'columnId': field} for head, field, width, align in columns]])

    def content(self):
        return text({'paper': {'width': self.width, 'height': self.height}, 'template': {'panels': [{
            'index': 0, 'name': 1, 'width': self.width, 'height': self.height, 'paperHeader': 0, 'paperFooter': round(self.height * 72 / 25.4),
            'paperNumberDisabled': not self.page_number, **({'paperNumberFormat': '第 ${paperNo} 页，共 ${paperCount} 页'} if self.page_number else {}),
            'printElements': self.elements}]}})


def item_label():
    page = Print(60, 40)
    page.words((8, 6, 154, 12), COMPANY, 7, color='#5B6B86').line(8, 20, 154)
    page.field((8, 23, 154, 16), 'name', '温湿度传感器主板', 11, bold=True).field((8, 40, 106, 12), 'spec', '四层板 沉金', 7, '规格')
    page.field((118, 40, 44, 12), 'unit', '片', 7, '单位').code((8, 56, 154, 38), 'code', 'IF2026120001')
    page.field((8, 96, 154, 10), 'code', 'IF2026120001', 7, align='center')
    return page.content()


def device_label():
    page = Print(70, 40)
    page.words((8, 6, 180, 12), COMPANY, 7, color='#5B6B86').line(8, 20, 182)
    page.field((8, 25, 110, 16), 'product', 'TH-100 温湿度传感器', 10, bold=True)
    page.field((8, 45, 110, 12), 'model', 'TH-100', 8, '型号').field((8, 60, 110, 12), 'serial', 'TH100-2609-0001', 8, '序列号')
    page.field((8, 75, 110, 12), 'day', '2026-12-25', 8, '检验日期').words((8, 91, 110, 12), '报修请扫右侧二维码', 7, color='#5B6B86')
    page.code((126, 30, 62, 62), 'serial', 'TH100-2609-0001', 'qrcode')
    return page.content()


def sale_out():
    page = Print(210, 297, True)
    page.words((40, 30, 515, 28), '销售出库单', 20, True, 'center').code((400, 62, 155, 34), 'no', 'XSCK20261225000001')
    page.field((400, 98, 155, 12), 'no', 'XSCK20261225000001', 8, align='center')
    page.field((40, 66, 340, 16), 'customer', '示例客户', 10, '客户').field((40, 86, 170, 16), 'day', '2026-12-25', 10, '出库日期')
    page.field((215, 86, 170, 16), 'keeper', '仓管员', 10, '经办人')
    page.table((40, 118, 515, 60), [('产品', 'product', 180, 'left'), ('规格', 'spec', 105, 'left'), ('单位', 'unit', 40, 'center'), ('数量', 'count', 50, 'right'),
                                    ('单价', 'price', 65, 'right'), ('金额', 'amount', 75, 'right')])
    page.field((40, 192, 515, 18), 'total', '0.00', 11, '合计金额（含税、折后，元）', True, 'right')
    page.words((40, 226, 170, 16), '仓库签字：').words((212, 226, 170, 16), '承运签字：').words((384, 226, 170, 16), '收货签字：')
    return page.content()


def check_slip():
    page = Print(80, 200)
    page.words((8, 8, 210, 20), '出库复核小票', 14, True, 'center').field((8, 32, 210, 14), 'no', 'XSCK20261225000001', 9, '单号')
    page.field((8, 47, 210, 14), 'customer', '示例客户', 9, '客户').field((8, 62, 210, 14), 'day', '2026-12-25', 9, '日期').line(8, 80, 210)
    page.table((8, 86, 210, 40), [('产品', 'product', 120, 'left'), ('单位', 'unit', 40, 'center'), ('数量', 'count', 50, 'right')], 8)
    page.words((8, 140, 210, 14), '复核人：＿＿＿＿＿＿　时间：＿＿＿＿', 9)
    return page.content()


def work_card():
    page = Print(148, 210)
    page.words((30, 24, 360, 26), '随工单', 18, True, 'center').code((300, 60, 90, 90), 'code', 'MO2026120001', 'qrcode')
    for index, (field, name, sample) in enumerate((('code', '工单号', 'MO2026120001'), ('product', '产品', 'TH-100 温湿度传感器'), ('plan', '计划数量', '200'),
                                                   ('due', '要求完成', '2026-12-31'))):
        page.field((30, 62 + index * 24, 250, 20), field, sample, 12, name).line(30, 84 + index * 24, 250)
    page.words((30, 176, 360, 18), '工序流转（完成一道签一道）', 11, True)
    for index, name in enumerate(('贴片', '插件焊接', '组装', '老化测试', '包装')):
        page.words((30, 202 + index * 30, 90, 20), f'{index + 1}. {name}', 11).words((130, 202 + index * 30, 130, 20), '操作员：', 10).words((265, 202 + index * 30, 125, 20), '日期：', 10)
        page.line(30, 226 + index * 30, 360)
    page.words((30, 372, 360, 34), '本单随产品流转，转序前核对数量；发现不良先隔离，再联系质检。', 9, color='#5B6B86')
    return page.content()


def small_print(width, height, field, title, size=14):
    """精简版打印模板：一个字段。"""
    return text({'paper': {'width': width, 'height': height}, 'template': {'panels': [{'width': width, 'height': height, 'printElements': [
        {'options': {'left': 8, 'top': 20, 'width': round(width * 2.8) - 16, 'height': 30, 'title': title, 'field': field, 'fontSize': size}, 'printElementType': {'type': 'text'}}]}]}})


# ========== UReport ==========

def ureport(title, heads, rows, widths):
    """固定内容的表格：标题、表头、明细、末行合计。"""
    border = ''.join(f'<{side}-border width="1" style="solid" color="180,190,205"/>' for side in ('left', 'right', 'top', 'bottom'))
    letters = [chr(ord('A') + index) for index in range(len(heads))]

    def cell(column, row, value, style, span=1):
        extra = f' col-span="{span}"' if span > 1 else ''
        return (f'<cell expand="None" name="{letters[column]}{row}" row="{row}" col="{column + 1}"{extra}><cell-style {style}</cell-style>'
                f'<simple-value><![CDATA[{value}]]></simple-value></cell>')

    parts = [cell(0, 1, title, 'font-size="16" forecolor="31,42,61" font-family="宋体" bold="true" align="center" valign="middle">', len(heads))]
    for column, head in enumerate(heads):
        parts.append(cell(column, 2, head, f'font-size="10" forecolor="31,42,61" font-family="宋体" bold="true" bgcolor="232,238,248" align="center" valign="middle">{border}'))
    for index, values in enumerate(rows):
        last = index == len(rows) - 1
        for column, value in enumerate(values):
            shown = f'{value:,}' if isinstance(value, (int, float)) else value
            parts.append(cell(column, index + 3, shown, f'font-size="10" forecolor="31,42,61" font-family="宋体"{" bold=" + chr(34) + "true" + chr(34) if last else ""} '
                                                        f'align="{"left" if column == 0 else "right"}" valign="middle">{border}'))
    parts += [f'<row row-number="{row}" height="{36 if row == 1 else 22}"/>' for row in range(1, len(rows) + 3)]
    parts += [f'<column col-number="{index + 1}" width="{width}"/>' for index, width in enumerate(widths)]
    parts.append('<paper type="A4" left-margin="60" right-margin="60" top-margin="60" bottom-margin="60" paging-mode="fitpage" fixrows="0" width="595" height="842" '
                 'orientation="portrait" html-report-align="center" bg-image="" html-interval-refresh-value="0" column-enabled="false"></paper>')
    return '<?xml version="1.0" encoding="UTF-8"?><ureport>' + ''.join(parts) + '</ureport>'


def small_ureport(value):
    """精简版 UReport：一格文字，最多九个字。纸张的三个属性、字号缺一个都打不开或导不出。"""
    return (f'<ureport><cell name="A1" row="1" col="1"><simple-value>{value}</simple-value><cell-style font-size="14"/></cell>'
            '<row row-number="1" height="60"/><column col-number="1" width="99"/><paper type="A4" orientation="portrait" paging-mode="fitpage"/></ureport>')
