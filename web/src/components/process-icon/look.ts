import type { IconTone } from '@/components/icon-tile'

import { QUICK_START_ENTRIES } from '@/config/quick-start'

interface ProcessLook {
  icon: string
  tone: IconTone
}

/** 自建流程没有固定标识，按名称里的关键字选图标；从上到下匹配第一个 */
const NAME_RULES: [RegExp, string, IconTone][] = [
  [/请假|休假|年假/, 'lucide:tree-palm', 'teal'],
  [/加班/, 'lucide:clock', 'violet'],
  [/补卡|考勤|签到|打卡/, 'lucide:map-pin-check', 'teal'],
  [/差旅|出差|外出/, 'lucide:plane', 'blue'],
  [/报销|费用/, 'lucide:receipt-text', 'ochre'],
  [/付款|借款|回款|收款|薪|工资/, 'lucide:banknote', 'ochre'],
  [/采购/, 'lucide:shopping-cart', 'rust'],
  [/用品|领用|物品|资产/, 'lucide:package-open', 'rust'],
  [/用印|印章/, 'lucide:stamp', 'plum'],
  [/用车|车辆|还车/, 'lucide:car', 'teal'],
  [/会议/, 'lucide:presentation', 'blue'],
  [/合同/, 'lucide:file-signature', 'violet'],
  [/公文|发文|收文|证明|文件/, 'lucide:file-text', 'blue'],
  [/入职|转正|离职|调岗|调动|招聘|录用/, 'lucide:user-round-check', 'plum']
]

/** 流程的图标与颜色：常用申请与工作台保持一致，其余按名称推断 */
export function getProcessLook(name = '', key = ''): ProcessLook {
  const entry = QUICK_START_ENTRIES.find((item) => item.key === key)
  if (entry) {
    return entry
  }
  const rule = NAME_RULES.find(([pattern]) => pattern.test(name))
  return rule ? { icon: rule[1], tone: rule[2] } : { icon: 'lucide:workflow', tone: 'violet' }
}
