"""审批流程：分类、表单、流程模型并发布，再用三张通用表单发起一批审批单。

审批线：发起人 → 部门负责人 →（金额较大、天数较长，或发起人自己就是部门负责人时）总经理。
行政类单据由林晓经办，报销和采购要过财务，转正和离职要过人事。

可以重复执行：正在使用的流程定义与这里写的一致就跳过，不一致才改模型并发布新版本；
审批单只清掉脚本自己发起的（带 demo_seed 变量），使用者发起的不动。
"""
import json

import lib
from lib import api, log, rows, sql

MARK = 'demo_seed'  # 脚本发起的审批单带这个流程变量，重跑时据此清理

# ---------- 分类 ----------

CATEGORIES = [
    ('attendance', '人事考勤', '请假、加班、出差、转正、离职'),
    ('finance', '财务报销', '费用报销、出差报销、采购'),
    ('office', '行政办公', '用品、用印、用车、会议室'),
    ('document', '公文流转', '公文发文与收文，从公文页面发起'),
    ('sales', '销售业务', '合同与回款审批，从 CRM 页面发起'),
    ('general', '通用审批', '没有专用表单的事项'),
]

USER_GROUPS = [
    ('采购评审', '一万元以上采购的评审人', ['admin', 'tangke', 'guomingyuan']),
    ('合同评审', '非标准合同条款的评审人', ['luchuan', 'tangke', 'chenyu']),
    ('应急值班', '夜间和周末的线上问题值班', ['mengqiu', 'linyichen', 'hanfei', 'suqing']),
    ('新人导师', '新同事入职前三个月的带教人', ['shenzhixing', 'linyichen', 'jiangwen', 'gaoyang']),
]

# ---------- 表单 ----------

# 表单设计器保存的整体设置
FORM_OPTION = {
    'form': {'labelPosition': 'right', 'size': 'default', 'labelWidth': '136px', 'hideRequiredAsterisk': False,
             'showMessage': True, 'inlineMessage': False},
    'submitBtn': True, 'resetBtn': False,
}


def compact(value):
    """表单设计器保存时用的紧凑 JSON；表单设置那一列只有 255 个字符。"""
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def field(kind, name, title, required=True, options=None, value=None, **props):
    """一个表单项，格式与表单设计器保存的一致。选项的值直接用中文，审批摘要会原样显示它。"""
    types = {'textarea': 'input', 'date': 'datePicker', 'number': 'inputNumber', 'file': 'FileUpload'}
    defaults = {
        'textarea': {'type': 'textarea', 'rows': 4},
        'date': {'type': 'date', 'format': 'YYYY-MM-DD', 'valueFormat': 'YYYY-MM-DD'},
        'file': {'maxNumber': 5, 'maxSize': 10,
                 'accept': ['pdf', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'jpg', 'jpeg', 'png']},
    }
    rule = {'type': types.get(kind, kind), 'field': name, 'title': title, 'info': '', '$required': required,
            'props': {**defaults.get(kind, {}), **props}}
    if options:
        rule['options'] = [{'label': text, 'value': text} for text in options]
    if value is not None:
        rule['value'] = value
    tag = 'textarea' if kind == 'textarea' else rule['type']
    return {**rule, '_fc_id': f'id_{name}', 'name': f'ref_{name}', '_fc_drag_tag': tag, 'display': True, 'hidden': False}


FORMS = {
    '通用审批': ('没有专用表单的事项', [
        field('input', 'subject', '事项', placeholder='一句话说明要办什么', maxlength=60, showWordLimit=True),
        field('select', 'kind', '类别', options=['制度与流程', '对外合作', '活动与物料', '系统与权限', '其他'],
              placeholder='请选择类别'),
        field('radio', 'urgency', '紧急程度', options=['普通', '加急'], value='普通'),
        field('textarea', 'detail', '说明', placeholder='背景、方案、需要谁配合、什么时候完成', maxlength=500, showWordLimit=True),
        field('file', 'attachments', '附件', required=False),
    ]),
    '采购申请': ('办公设备、软件服务、市场物料等采购', [
        field('input', 'item', '采购内容', placeholder='名称、规格和数量', maxlength=60, showWordLimit=True),
        field('select', 'category', '采购类别', options=['办公设备', '软件服务', '市场物料', '日常用品', '其他'],
              placeholder='请选择采购类别'),
        field('number', 'amount', '预计金额（元）', min=0, precision=2, step=100),
        field('date', 'expectedDate', '期望到货', placeholder='请选择日期'),
        field('textarea', 'reason', '采购理由', placeholder='用在哪里，现有的为什么不够用', maxlength=300, showWordLimit=True),
        field('file', 'quotations', '报价单', required=False),
    ]),
    '证明开具': ('在职证明、收入证明等盖章文件', [
        field('select', 'proof', '证明类型', options=['在职证明', '收入证明', '实习证明'], placeholder='请选择证明类型'),
        field('input', 'purpose', '用途', placeholder='例如：办理居住证', maxlength=40),
        field('number', 'copies', '份数', value=1, min=1, max=10, precision=0),
        field('date', 'needDate', '需要日期', placeholder='请选择日期'),
        field('textarea', 'remark', '备注', required=False, placeholder='对抬头、语言、格式的要求', maxlength=200),
    ]),
}


# ---------- 流程 ----------

class Flow:
    """仿钉钉流程的节点。人员和部门编号从数据库取，所以要在运行时创建。"""

    def __init__(self):
        people = lib.people()
        gm, admin = lib.user_id('chenyu'), lib.user_id('admin')
        # 部门负责人：第一步的审批人就是自己，所以他们的单据直接由总经理审批
        self.heads = [p['id'] for p in people if p['leader_id'] == p['id'] and p['id'] != gm]
        self.leader = self.approver('LeaderApprove', '部门负责人审批', 37, 1, '发起人的部门负责人')
        self.manager = self.approver('ManagerApprove', '总经理审批', 30, gm, '指定成员：陈屿')
        self.office = self.approver('OfficeApprove', '行政审批', 30, admin, '指定成员：林晓')
        self.hr = self.approver('HrApprove', '人事审批', 21, lib.dept_id('人事行政部'), '部门的负责人：人事行政部')
        self.finance = self.approver('FinanceApprove', '财务审批', 21, lib.dept_id('财务部'), '部门的负责人：财务部')

    @staticmethod
    def approver(node, name, strategy, param, text):
        """审批节点：审批人就是发起人时跳过；找不到审批人时转给流程管理员（林晓），不会卡住也不会自动通过。"""
        return {
            'id': node, 'type': 11, 'name': name, 'showText': text, 'candidateStrategy': strategy,
            'candidateParam': str(param), 'approveType': 1, 'approveMethod': 1, 'signEnable': False,
            'reasonRequire': False, 'rejectHandler': {'type': 1}, 'assignStartUserHandlerType': 2,
            'assignEmptyHandler': {'type': 4}, 'timeoutHandler': {'enable': False},
        }

    @staticmethod
    def copy(*usernames):
        """抄送节点。"""
        found = [lib.person(username) for username in usernames]
        return {'id': 'CopyTask', 'type': 12, 'name': '抄送', 'showText': '指定成员：' + ','.join(p['name'] for p in found),
                'candidateStrategy': 30, 'candidateParam': ','.join(str(p['id']) for p in found)}

    def escalate(self, limit=None):
        """条件分支：超过限额，或发起人是部门负责人时，由总经理审批。limit 形如 ('days', 3, '请假超过 3 天')。"""
        by_head = {'and': False, 'rules': [
            {'opCode': '==', 'leftSide': 'PROCESS_START_USER_ID', 'rightSide': str(number)} for number in self.heads]}
        conditions, text = [by_head], '发起人是部门负责人'
        if limit:
            name, most, words = limit
            conditions.insert(0, {'and': True, 'rules': [{'opCode': '>', 'leftSide': name, 'rightSide': str(most)}]})
            text = f'{words}，或发起人是部门负责人'
        return {'id': 'LimitBranch', 'type': 51, 'name': '条件分支', 'conditionNodes': [
            {'id': 'FlowManager', 'type': 50, 'name': '总经理审批', 'showText': text, 'childNode': self.manager,
             'conditionSetting': {'defaultFlow': False, 'conditionType': 2,
                                  'conditionGroups': {'and': False, 'conditions': conditions}}},
            {'id': 'FlowDefault', 'type': 50, 'name': '其它情况', 'showText': '未满足其它条件时，将进入此分支',
             'conditionSetting': {'defaultFlow': True}},
        ]}

    @staticmethod
    def chain(*nodes):
        """按顺序连起来，补上发起人和结束节点。"""
        tail = {'id': 'EndEvent', 'type': 1, 'name': '结束'}
        for node in reversed(nodes):
            tail = {**node, 'childNode': tail}
        return {'id': 'StartUserNode', 'type': 10, 'name': '发起人', 'showText': '全部成员可以发起流程', 'childNode': tail}


def business(name, category, create, view, nodes, title=None, visible=True, about=''):
    """使用业务页面的流程。create 是发起时打开的路由，view 是审批页内嵌的详情组件。"""
    return {'name': name, 'category': category, 'nodes': nodes, 'title': title, 'visible': visible, 'about': about,
            'form': {'formType': 20, 'formCustomCreatePath': create, 'formCustomViewPath': view}}


def generic(name, category, nodes, title, summary, about=''):
    """使用动态表单的流程，表单与流程同名。summary 是审批列表里显示的字段。"""
    return {'name': name, 'category': category, 'nodes': nodes, 'title': title, 'visible': True, 'about': about,
            'form': {'formType': 10}, 'summary': summary}


def processes():
    """{流程标识: 定义}，顺序就是发起页面里的顺序。流程标识由业务代码写死，不能改。"""
    f = Flow()
    return {
        # 人事考勤
        'oa_leave_apply': business(
            '请假申请', 'attendance', '/oa/process/leave', '/oa/leave/detail/index.vue',
            [f.leader, f.escalate(('days', 3, '请假超过 3 天')), f.copy('songhe', 'zhaoheng')],
            '请假申请（{days} 天）', about='3 天以内由部门负责人审批，超过 3 天再由总经理审批'),
        'oa_overtime_apply': business(
            '加班申请', 'attendance', '/oa/process/overtime', '/oa/overtime/detail/index.vue',
            [f.leader, f.escalate()], '加班申请（{days} 天）', about='加班前提交，由部门负责人审批'),
        'oa_travel_apply': business(
            '出差申请', 'attendance', '/oa/travel/apply', '/oa/travel/apply/detail/index.vue',
            [f.leader, f.escalate(('days', 5, '出差超过 5 天')), f.copy('zhaoheng')],
            '出差申请（{days} 天）', about='通过后抄送行政，协助订票和住宿'),
        'oa_regular_apply': business(
            '转正申请', 'attendance', '/oa/process/regular', '/oa/regular/detail/index.vue',
            [f.leader, f.hr, f.escalate()], about='试用期满前两周提交'),
        'oa_resign_apply': business(
            '离职申请', 'attendance', '/oa/process/resign', '/oa/resign/detail/index.vue',
            [f.leader, f.hr, f.manager], about='提交前请先和部门负责人沟通，并指定交接人'),
        # HRM 考勤自带的请假，与上面的请假是两套单据，从员工端发起
        'hrm_attendance_leave': business(
            '考勤请假', 'attendance', '/hrm/portal/attendance/report',
            '/hrm/attendance/leave/attendance-leave-process-detail.vue',
            [f.leader, f.escalate(('day', 3, '请假超过 3 天')), f.copy('songhe', 'zhaoheng')],
            '考勤请假（{day} 天）', visible=False, about='从 HRM 员工端发起，用于考勤统计'),
        'oa_leave': business(
            '请假示例', 'attendance', '/bpm/oa/leave/create', '/bpm/oa/leave/detail/index.vue',
            [f.leader, f.escalate(('day', 3, '请假超过 3 天'))],
            '请假示例（{day} 天）', visible=False, about='工作流模块自带的示例，日常请假使用请假申请'),
        # 财务报销
        'oa_reimbursement': business(
            '费用报销', 'finance', '/oa/process/reimbursement', '/oa/reimbursement/detail/index.vue',
            [f.leader, f.finance, f.escalate(('totalPrice', 5000, '报销金额超过 5000 元'))],
            '费用报销（{totalPrice} 元）', about='发生后一个月内提交；超过 5000 元需要总经理审批'),
        'oa_travel_reimbursement': business(
            '出差报销', 'finance', '/oa/travel/reimbursement', '/oa/travel/reimbursement/detail/index.vue',
            [f.leader, f.finance, f.escalate(('days', 5, '出差超过 5 天'))],
            '出差报销（{days} 天）', about='出差结束后两周内提交'),
        'purchase_apply': generic(
            '采购申请', 'finance',
            [f.leader, f.office, f.finance, f.escalate(('amount', 5000, '预计金额超过 5000 元')), f.copy('zhaoheng')],
            '采购申请：{item}', ['amount', 'category', 'expectedDate'],
            '行政先核对库存和报价，再由财务审批；超过 5000 元需要总经理审批'),
        # 行政办公
        'oa_supply_apply': business(
            '用品领用', 'office', '/oa/supply/apply', '/oa/supply/apply/detail/index.vue',
            [f.leader, f.office], about='通过后到行政前台领取'),
        'oa_seal_apply': business(
            '用印申请', 'office', '/oa/seal/apply', '/oa/seal/apply/detail/index.vue',
            [f.leader, f.office], about='合同、证明等文件盖章'),
        'oa_vehicle_apply': business(
            '用车申请', 'office', '/oa/vehicle/apply', '/oa/vehicle/apply/detail/index.vue',
            [f.leader, f.office], about='至少提前半天申请'),
        'oa_vehicle_return': business(
            '还车申请', 'office', '/oa/vehicle/return', '/oa/vehicle/return/detail/index.vue',
            [f.office], about='用车结束后登记里程和归还时间'),
        'oa_meeting_room_booking': business(
            '会议室预定', 'office', '/oa/meetingroom/booking', '/oa/meetingroom/booking/detail/index.vue',
            [f.office], about='需要审批的会议室才会发起，其它会议室预定后直接生效'),
        # 公文流转、销售业务：要先有公文、合同或回款，从业务页面发起，不放在发起页面里
        'oa_official_doc_send': business(
            '公文发文', 'document', '/oa/officialdoc/send', '/oa/officialdoc/send/detail/index.vue',
            [f.leader, f.office, f.manager], visible=False, about='部门负责人会签，行政核稿，总经理签发'),
        'oa_official_doc_receive': business(
            '公文收文', 'document', '/oa/officialdoc/receive', '/oa/officialdoc/receive/detail/index.vue',
            [f.leader, f.escalate()], visible=False, about='收文部门签收并给出处理意见'),
        'crm-contract-audit': business(
            '合同审批', 'sales', '/crm/contract', '/crm/contract/detail/index.vue',
            [f.leader, f.manager], visible=False, about='销售总监审核商务条款，总经理批准'),
        'crm-receivable-audit': business(
            '回款审批', 'sales', '/crm/receivable', '/crm/receivable/detail/index.vue',
            [f.leader, f.escalate()], visible=False, about='销售总监核对回款与合同'),
        # 通用
        'general_approval': generic(
            '通用审批', 'general', [f.leader, f.escalate()], '{subject}', ['kind', 'urgency'],
            '没有专用表单的事项走这里'),
        'proof_apply': generic(
            '证明开具', 'general', [f.hr, f.copy('zhaoheng')], '{proof}开具', ['proof', 'purpose'],
            '通过后由行政盖章，到前台领取'),
    }


# ---------- 审批单 ----------

def samples():
    """[(流程标识, 发起人, 几个工作日前, 提交时刻, 表单内容, [(隔多少工作分钟, 动作, 意见)])]。

    动作按审批顺序排列：yes 通过，no 驳回，cancel 发起人撤销。动作没有走完的就停在下一位审批人那里。
    """
    def date(offset):
        found = lib.next_workday(lib.today(), offset)
        return f'{found.month} 月 {found.day} 日'

    def iso(offset):
        return lib.next_workday(lib.today(), offset).isoformat()

    yes, no, cancel = 'yes', 'no', 'cancel'

    def general(subject, kind, detail, urgency='普通'):
        return {'subject': subject, 'kind': kind, 'urgency': urgency, 'detail': detail, 'attachments': []}

    def purchase(item, category, amount, expected, reason):
        return {'item': item, 'category': category, 'amount': amount, 'expectedDate': iso(expected), 'reason': reason,
                'quotations': []}

    def proof(kind, purpose, copies, need, remark=''):
        return {'proof': kind, 'purpose': purpose, 'copies': copies, 'needDate': iso(need), 'remark': remark}

    saturday = lib.day((5 - lib.today().weekday()) % 7)
    return [
        # 通用审批：部门负责人 →（部门负责人发起的）总经理
        ('general_approval', 'suqing', 14, '10:08', general(
            '回归测试用例归档规则', '制度与流程', '已下线功能的用例移到归档目录，保留一个季度后删除；每个版本发布当天由当值测试整理。'),
         [(96, yes, '同意，先从排班模块开始整理。')]),
        ('general_approval', 'jiangwen', 12, '10:12', general(
            '排班与报表模块的客户访谈', '对外合作',
            f'计划在 {date(-10)} 至 {date(-6)} 访谈 6 家客户，了解排班和报表两个模块的使用情况，访谈提纲已放进知识库。'),
         [(52, yes, '同意，访谈记录当天整理到知识库。')]),
        ('general_approval', 'duheng', 10, '14:26', general(
            '年度用户沙龙的场地与流程', '活动与物料', '规模 60 人，半天。上午两场分享，下午分组讨论。场地倾向选公司附近的共享会议中心，交通方便。'),
         [(175, yes, '同意。分享嘉宾提前一周对一次稿。')]),
        ('general_approval', 'qinzhu', 9, '09:41', general(
            '客户成功月报改版', '制度与流程', '月报从 14 页精简到 6 页，只保留续约风险、工单响应和功能使用三部分，从下个月开始执行。'),
         [(68, yes, '同意，续约风险那一页放在最前面。')]),
        ('general_approval', 'zhaoheng', 8, '16:05', general(
            '四楼工位调整', '其他', '测试组搬到靠窗一侧，与前端组相邻；空出的 6 个工位留给下季度入职的同事。周六搬，不影响上班。'),
         [(121, yes, '同意，搬之前把网口和电源位置贴好标签。')]),
        ('general_approval', 'linyichen', 7, '11:20', general(
            '日志保留时间延长到 90 天', '系统与权限', '排查问题时经常需要一个月之前的日志。存储每月多占用约 120 GB，现有容量够用。'),
         [(39, yes, '同意，先改生产环境。')]),
        ('general_approval', 'panyue', 6, '10:33', general(
            '展会主视觉定稿', '活动与物料', '主视觉和三块展板的设计稿已完成，请确认后交付印刷。'),
         [(207, no, '主标题字号偏小，三米外看不清。调整后重新提交。')]),
        ('general_approval', 'hanfei', 5, '15:48', general(
            '接口文档改用统一模板', '制度与流程', '新接口的文档统一使用示例模板，写清错误码和权限要求。'),
         [(64, cancel, '先和前端组对齐字段命名，下周再提交。')]),
        ('general_approval', 'panyue', 4, '09:52', general(
            '展会主视觉定稿（第二版）', '活动与物料', '主标题字号放大一倍，副标题缩短为一行；三块展板的留白统一。'),
         [(83, yes, '可以，交付印刷前再核对一次尺寸。')]),
        ('general_approval', 'zhouyining', 3, '11:06', general(
            '下季度外包插画预算', '其他', '产品引导页和帮助中心需要约 24 张插画，内部排期不够，计划外包 60%，预算 1.8 万元。'), []),
        ('general_approval', 'mengqiu', 2, '15:17', general(
            '生产数据库例行维护', '系统与权限',
            f'计划在 {saturday.month} 月 {saturday.day} 日 22:00 至次日 00:30 升级数据库小版本，期间系统只读。回退方案和通知文案已写进知识库。',
            '加急'), []),
        ('general_approval', 'fangzhou', 1, '10:44', general(
            '组件库文档站开放给全员', '系统与权限', '产品和测试同事经常要查组件的用法，希望把文档站的访问范围从研发部扩大到全公司，内容不含敏感信息。'), []),
        # 采购申请：部门负责人 → 行政 → 财务 →（超过 5000 元）总经理
        ('purchase_apply', 'xutang', 15, '09:35', purchase(
            '展位搭建与现场服务', '市场物料', 28000, -2, '下月行业展会的 36 平方米展位，含设计、搭建、撤展和两天现场服务，三家报价中取中间价。'),
         [(58, yes, '三家报价都已核对。'), (146, yes, '在年度市场预算内。'), (203, yes, '同意，合同签订前让陆川看一遍条款。')]),
        ('purchase_apply', 'mengqiu', 13, '14:10', purchase(
            '备份硬盘 4 块（单块 8 TB）', '办公设备', 3960, -5, '离线备份的现有硬盘剩余空间不到 15%，按每周全量备份计算只够用五周。'),
         [(33, yes, '同意。'), (92, yes, '库存没有同规格的，按报价采购。'), (110, yes, '同意。')]),
        ('purchase_apply', 'fangzhou', 11, '10:26', purchase(
            '机械键盘 2 把', '办公设备', 798, -7, '前端组新增两个工位，现有备用键盘按键失灵。'),
         [(24, yes, '同意。'), (71, yes, '备用键盘已核对，确实需要更换。'), (185, yes, '同意。')]),
        ('purchase_apply', 'linyichen', 10, '09:58', purchase(
            '测试手机 2 台', '办公设备', 5980, -3, '现有测试机都是三年前的机型，新版本系统上的兼容问题无法复现。'),
         [(47, yes, '同意，两台分别装不同的系统版本。'), (134, yes, '报价已核对。'), (88, yes, '同意。'), (156, yes, '同意。')]),
        ('purchase_apply', 'bailu', 8, '11:12', purchase(
            '商用字体年度授权', '软件服务', 4200, 5, '宣传物料和产品界面使用的字体授权本月底到期。'),
         [(41, yes, '同意，授权范围要包含移动端。'), (150, yes, '供应商报价已核对。'),
          (97, no, '今年的软件服务预算已经用完，请列入下季度预算后再提交。')]),
        ('purchase_apply', 'panyue', 3, '10:19', purchase(
            '产品宣传册印刷 800 份', '市场物料', 6400, 8, '展会现场发放 500 份，其余给销售拜访客户使用。157 克铜版纸，24 页。'),
         [(36, yes, '同意，定稿已确认。'), (118, yes, '两家报价取低价。'), (142, yes, '同意。')]),
        ('purchase_apply', 'zhaoheng', 2, '09:47', purchase(
            '直饮水机滤芯（一年用量）', '日常用品', 1280, 6, '两台直饮水机的滤芯每季度更换一次，库存已用完。'),
         [(55, yes, '同意。')]),
        ('purchase_apply', 'gaoyang', 1, '13:52', purchase(
            '客户拜访资料袋 200 个', '市场物料', 960, 7, '一季度客户拜访使用，印公司名称和联系方式。'),
         [(44, yes, '同意。')]),
        ('purchase_apply', 'duheng', 1, '16:23', purchase(
            '直播补光灯和领夹麦克风', '办公设备', 1460, 5, '产品直播从下月起每两周一场，目前借用的设备收音不清楚。'), []),
        # 证明开具：人事
        ('proof_apply', 'qinzhu', 12, '13:40', proof('在职证明', '办理租房备案', 1, -11),
         [(46, yes, '已出具，请到行政前台领取。')]),
        ('proof_apply', 'yaolan', 9, '10:05', proof('收入证明', '申请住房贷款', 2, -7, '抬头写贷款银行名称，附近 12 个月收入。'),
         [(130, yes, '已盖章两份，请到行政前台领取。')]),
        ('proof_apply', 'weiran', 6, '15:31', proof('在职证明', '办理签证', 1, -4, '需要中英文对照。'),
         [(74, yes, '中英文版本已出具。')]),
        ('proof_apply', 'suqing', 3, '09:29', proof('收入证明', '办理信用卡', 1, 1),
         [(112, no, '收入证明需要写明接收单位，请在备注里补充后重新提交。')]),
        ('proof_apply', 'yejun', 1, '11:38', proof('在职证明', '办理居住证', 1, 3), []),
    ]


# ---------- 写入 ----------

def run(ctx):
    online = lib.at(lib.next_workday(lib.day(-420)), '10:00')  # 系统上线日，配置类数据的创建时间
    seed_categories(online)
    seed_user_groups(online)
    forms = seed_forms(online)
    seed_models(forms, online)
    seed_samples()


def covers(actual, wanted):
    """actual 是否已包含 wanted 的全部内容。后端会多返回一些空字段，忽略。"""
    if isinstance(wanted, dict):
        return isinstance(actual, dict) and all(covers(actual.get(key), value) for key, value in wanted.items())
    if isinstance(wanted, list):
        return isinstance(actual, list) and len(actual) == len(wanted) and all(map(covers, actual, wanted))
    return actual == wanted


def seed_categories(online):
    current = {row['code']: row for row in api('admin', 'GET', '/bpm/category/page', {'pageSize': 100})['list']}
    for sort, (code, name, about) in enumerate(CATEGORIES, 1):
        wanted = {'code': code, 'name': name, 'description': about, 'status': 0, 'sort': sort}
        row = current.get(code)
        if row is None:
            lib.backdate('bpm_category', api('admin', 'POST', '/bpm/category/create', wanted), online)
        elif not covers(row, wanted):
            api('admin', 'PUT', '/bpm/category/update', {'id': row['id'], **wanted})


def seed_user_groups(online):
    current = {row['name']: row for row in api('admin', 'GET', '/bpm/user-group/page', {'pageSize': 100})['list']}
    for name, about, members in USER_GROUPS:
        users = [lib.user_id(username) for username in members]
        wanted = {'name': name, 'description': about, 'userIds': users, 'status': 0}
        row = current.get(name)
        if row is None:
            lib.backdate('bpm_user_group', api('admin', 'POST', '/bpm/user-group/create', wanted), online)
        elif sorted(row['userIds']) != sorted(users) or row['description'] != about:
            api('admin', 'PUT', '/bpm/user-group/update', {'id': row['id'], **wanted})


def seed_forms(online):
    """动态表单，返回 {名称: 编号}。"""
    current = {row['name']: row for row in api('admin', 'GET', '/bpm/form/page', {'pageSize': 100})['list']}
    numbers = {}
    for name, (about, fields) in FORMS.items():
        wanted = {'name': name, 'remark': about, 'status': 0, 'conf': compact(FORM_OPTION),
                  'fields': [compact(item) for item in fields]}
        row = current.get(name)
        if row is None:
            numbers[name] = api('admin', 'POST', '/bpm/form/create', wanted)
            lib.backdate('bpm_form', numbers[name], online)
            continue
        numbers[name] = row['id']
        if not covers(api('admin', 'GET', '/bpm/form/get', {'id': row['id']}), wanted):
            api('admin', 'PUT', '/bpm/form/update', {'id': row['id'], **wanted})
    return numbers


def seed_models(forms, online):
    """流程模型，与正在使用的流程定义不一致时更新并发布。"""
    models = {row['key']: row for row in api('admin', 'GET', '/bpm/model/list') or []}
    released = 0
    for key, item in processes().items():
        form = dict(item['form'])
        if form['formType'] == 10:
            form['formId'] = forms[item['name']]
        wanted = {
            'name': item['name'], 'category': item['category'], 'description': item['about'], 'visible': item['visible'],
            **form, 'startUserIds': [], 'startDeptIds': [], 'managerUserIds': [lib.user_id('admin')],
            'allowCancelRunningProcess': True, 'allowWithdrawTask': False, 'autoApprovalType': 1,
            'titleSetting': {'enable': bool(item['title']), 'title': item['title'] or ''},
            'summarySetting': {'enable': bool(item.get('summary')), 'summary': item.get('summary', [])},
        }
        flow = Flow.chain(*item['nodes'])
        active = api('admin', 'GET', '/bpm/process-definition/get', {'key': key}) or {}
        expected = {**wanted, 'key': key, 'modelType': 20}
        if form['formType'] == 10:
            expected['formConf'] = compact(FORM_OPTION)
            expected['formFields'] = [compact(rule) for rule in FORMS[item['name']][1]]
        if covers(active, expected) and covers(json.loads(active.get('simpleModel') or 'null'), flow):
            continue
        body = {**wanted, 'key': key, 'type': 20, 'simpleModel': flow}
        model = models.get(key)
        if model:
            detail = api('admin', 'GET', '/bpm/model/get', {'id': model['id']})
            api('admin', 'PUT', '/bpm/model/update', {**body, 'id': model['id'], 'sort': detail.get('sort')})
            number = model['id']
        else:
            number = api('admin', 'POST', '/bpm/model/create', body)
        api('admin', 'POST', '/bpm/model/deploy', params={'id': number})
        if not model:
            sql('UPDATE ACT_RE_MODEL SET CREATE_TIME_ = %s, LAST_UPDATE_TIME_ = %s WHERE ID_ = %s', online, online, number)
            sql('''UPDATE ACT_RE_DEPLOYMENT d JOIN ACT_RE_PROCDEF p ON p.DEPLOYMENT_ID_ = d.ID_
                   SET d.DEPLOY_TIME_ = %s WHERE p.KEY_ = %s''', online, key)
            sql('''UPDATE bpm_process_definition_info i JOIN ACT_RE_PROCDEF p ON p.ID_ = i.process_definition_id
                   SET i.create_time = %s, i.update_time = %s WHERE p.KEY_ = %s''', online, online, key)
        released += 1
    log(f'流程 {len(processes())} 个，本次发布 {released} 个')


def seed_samples():
    """用动态表单发起审批单，并把时间改到过去。"""
    mine = [row['id'] for row in rows('SELECT DISTINCT PROC_INST_ID_ AS id FROM ACT_HI_VARINST WHERE NAME_ = %s', MARK)]
    lib.drop_process(*mine)
    definitions = {}
    items = samples()
    for key, username, days, clock, values, steps in items:
        if key not in definitions:
            definitions[key] = api('admin', 'GET', '/bpm/process-definition/get', {'key': key})['id']
        process = api(username, 'POST', '/bpm/process-instance/create',
                      {'processDefinitionId': definitions[key], 'variables': {**values, MARK: True}})
        moment = started = lib.at(lib.next_workday(lib.today(), -days), clock)
        finished = []
        for minutes, action, reason in steps:
            moment = lib.later(moment, minutes)
            finished.append(moment)
            if action == 'yes':
                lib.approve(process, reason, steps=1)
            elif action == 'no':
                lib.reject(process, reason)
            else:
                api(username, 'DELETE', '/bpm/process-instance/cancel-by-start-user',
                    data={'id': process, 'reason': reason}, params={})
        lib.retime_process(process, started, *finished)
    log(f'审批单 {len(items)} 条')
