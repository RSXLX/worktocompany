import dayjs from 'dayjs'

/** 列表里的时间：今天显示时刻，昨天显示「昨天」，今年显示月日，更早带年份 */
export function formatListTime(time?: dayjs.ConfigType) {
  if (!time) {
    return ''
  }
  const date = dayjs(time)
  const now = dayjs()
  if (date.isSame(now, 'day')) {
    return date.format('HH:mm')
  }
  if (date.isSame(now.subtract(1, 'day'), 'day')) {
    return '昨天'
  }
  return date.format(date.isSame(now, 'year') ? 'M月D日' : 'YYYY-MM-DD')
}

/** 截止日期与今天的关系 */
export function getDueInfo(time?: dayjs.ConfigType) {
  if (!time) {
    return { text: '未定日期', tone: 'none', days: Number.MAX_SAFE_INTEGER }
  }
  const days = dayjs(time).startOf('day').diff(dayjs().startOf('day'), 'day')
  if (days < 0) {
    return { text: `逾期 ${-days} 天`, tone: 'overdue', days }
  }
  if (days < 2) {
    return { text: days === 0 ? '今天' : '明天', tone: 'soon', days }
  }
  return { text: dayjs(time).format('M月D日'), tone: 'normal', days }
}
