/**
 * 详情、表单弹窗体积较大：第一次打开时才加载组件，加载完成后调用它的 open 方法
 *
 * 模板里写 `<XxxDetail v-if="dialog.mounted" :ref="dialog.setRef" />`，打开用 `dialog.open(...)`
 */
export function useLazyDialog() {
  const mounted = ref(false)
  let instance: { open: (...args: any[]) => unknown } | undefined
  let pendingArgs: any[] | undefined

  /** 组件就绪后，补上加载期间的打开请求 */
  function setRef(value: any) {
    instance = value ?? undefined
    if (instance && pendingArgs) {
      const args = pendingArgs
      pendingArgs = undefined
      instance.open(...args)
    }
  }

  function open(...args: any[]) {
    if (instance) {
      instance.open(...args)
      return
    }
    pendingArgs = args
    mounted.value = true
  }

  return reactive({ mounted, setRef, open })
}
