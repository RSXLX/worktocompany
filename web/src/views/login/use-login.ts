import type { AuthLoginRespVO } from '@/api/login/types'
import type { TenantRespVO } from '@/api/system/tenant'
import type { FormInstance } from 'element-plus'

import { useIntervalFn } from '@vueuse/core'

import { getTenantByWebsite } from '@/api/login'
import { getSimpleTenantList } from '@/api/system/tenant'
import { getTenantId, setTenantId, setToken } from '@/utils/auth'

/** 登录表单状态枚举 */
export enum LoginStateEnum {
  LOGIN, // 账号登录
  REGISTER, // 注册
  RESET_PASSWORD, // 重置密码
  MOBILE, // 手机登录
  QR_CODE, // 二维码登录
  SSO // SSO 授权登录
}

/** 第三方登录回调的参数：登录成功的同时绑定该第三方账号 */
export interface LoginSocialCallback {
  type: string
  code: string
  state: string
}

const currentState = ref(LoginStateEnum.LOGIN)

/** 登录表单的当前状态 */
export function useLoginState() {
  function setLoginState(state: LoginStateEnum) {
    currentState.value = state
  }
  const getLoginState = computed(() => currentState.value)

  function handleBackLogin() {
    setLoginState(LoginStateEnum.LOGIN)
  }

  return {
    setLoginState,
    getLoginState,
    handleBackLogin
  }
}

let tenantPromise: Promise<[TenantRespVO[], TenantRespVO | null]> | undefined // 同时挂载的表单共用一次请求

/** 登录页的租户下拉：只列出启用的租户，表单提交前把选中的租户保存为请求租户 */
export function useLoginTenant() {
  const tenantEnable = import.meta.env.VITE_APP_TENANT_ENABLE === 'true'
  const tenantList = ref<TenantRespVO[]>([])

  /** 加载租户列表，返回默认选中的启用租户编号：指定的租户编号 > 域名绑定 > 上次登录 > 指定的租户名 > 唯一的租户 */
  async function loadTenantList(tenantName?: string, preferredTenantId?: number) {
    if (!tenantEnable) {
      return undefined
    }
    tenantPromise ??= Promise.all([
      getSimpleTenantList(),
      getTenantByWebsite(location.host)
    ]).finally(() => {
      tenantPromise = undefined
    })
    const [list, websiteTenant] = await tenantPromise
    tenantList.value = list
    const defaultTenantName = tenantName || import.meta.env.VITE_APP_DEFAULT_LOGIN_TENANT
    return [
      preferredTenantId,
      websiteTenant?.id,
      getTenantId(),
      list.find((item) => item.name === defaultTenantName)?.id,
      list.length === 1 ? list[0].id : undefined
    ].find((id) => list.some((item) => item.id === id))
  }

  /** 校验表单的租户字段，通过后保存为后续请求的租户 */
  async function validateTenant(form: FormInstance | undefined, tenantId?: number) {
    if (!tenantEnable) {
      return true
    }
    const valid = await form?.validateField('tenantId', () => undefined)
    if (!valid) {
      return false
    }
    setTenantId(tenantId!)
    return true
  }

  return { tenantEnable, tenantList, loadTenantList, validateTenant }
}

/** 滑块验证码的图片尺寸：固定 2:1，手机上按屏幕宽度缩小 */
export function getCaptchaSize() {
  const width = Math.min(400, window.innerWidth - 66)
  return { width: `${width}px`, height: `${width / 2}px` }
}

const SMS_INTERVAL = 60 // 两次获取验证码的间隔，单位：秒

/** 短信验证码的倒计时，发送成功后调用 start */
export function useSmsCountdown() {
  const seconds = ref(0)
  const { pause, resume } = useIntervalFn(
    () => {
      seconds.value -= 1
      if (seconds.value <= 0) {
        pause()
      }
    },
    1000,
    { immediate: false }
  )

  function start() {
    seconds.value = SMS_INTERVAL
    resume()
  }

  return { seconds, start }
}

/**
 * 登录、注册、第三方登录成功后的跳转目标：只接受站内绝对路径（以 / 开头且不是 // 协议相对地址），
 * 其它值（空、非字符串如路由 query 的数组、相对路径、外部地址）回到首页。返回字符串，由 router.push 按原样解析 query、hash
 */
export function resolveLoginRedirect(redirect: unknown): string {
  return typeof redirect === 'string' && redirect.startsWith('/') && !redirect.startsWith('//')
    ? redirect
    : '/'
}

/** 登录成功后保存令牌，并回到登录前要去的页面 */
export function useEnterSystem() {
  const { currentRoute, push } = useRouter()

  /** 路由守卫会先加载用户与菜单，返回的 Promise 在页面打开后才完成，期间保持按钮的加载状态 */
  return async (token: AuthLoginRespVO, redirect: unknown = currentRoute.value.query.redirect) => {
    setToken(token)
    await push(resolveLoginRedirect(redirect))
  }
}
