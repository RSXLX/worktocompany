/**
 * 汉字拼音首字母：利用浏览器自带的中文排序规则，与每个声母的第一个字比较得出，不引入拼音词库。
 * 只用于搜索匹配，多音字取排序所用的读音
 */
const LETTERS = 'ABCDEFGHJKLMNOPQRSTWXYZ'
const BOUNDARIES = '阿八嚓哒妸发旮哈讥咔垃妈拏噢妑七呥仨他穵夕丫帀'

const collator = new Intl.Collator('zh-CN-u-co-pinyin')
const cache = new Map<string, string>()

const getInitial = (char: string): string => {
  if (!/[\u4e00-\u9fa5]/.test(char)) {
    return char.toLowerCase()
  }
  let initial = cache.get(char)
  if (initial === undefined) {
    let index = BOUNDARIES.length - 1
    while (index > 0 && collator.compare(char, BOUNDARIES[index]) < 0) {
      index--
    }
    initial = LETTERS[index].toLowerCase()
    cache.set(char, initial)
  }
  return initial
}

/** 文本的拼音首字母，如「请假申请」→ qjsq */
export const getPinyinInitials = (text: string): string => [...text].map(getInitial).join('')
