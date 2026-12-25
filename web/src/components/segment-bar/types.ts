export interface SegmentBarItem {
  name: string
  value: number
  color?: string // 默认按图表分类色顺序；有固定含义时传入，如 var(--el-color-success)
}
