export interface SideNavItem {
  key: string | number
  label: string
  icon?: string
  color?: string // 以色点代替图标，用于标签、日历
  count?: number // 右侧计数，0 不显示
  accent?: boolean // 计数用强调色，表示未读
}
