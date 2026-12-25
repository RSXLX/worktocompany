/** 等待打开新建表单的路由名称 */
let pendingRoute = ''

/** 进入业务列表页后直接弹出新建表单，配合目标页面里的 useCreateAction 使用 */
export const requestCreate = (routeName: string) => {
  pendingRoute = routeName
}

/**
 * 在业务列表页中调用：从工作台「发起申请」等入口进来时，打开新建表单
 *
 * @param open 打开表单的函数
 */
export const useCreateAction = (open: () => void) => {
  const { name } = useRoute()
  const run = () => {
    if (!pendingRoute || pendingRoute !== name) {
      return
    }
    pendingRoute = ''
    nextTick(open)
  }
  // 列表页可能是首次打开，也可能是从缓存恢复
  onMounted(run)
  onActivated(run)
}
