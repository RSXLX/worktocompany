import type { TenantRespVO } from '@/api/system/tenant'

import { createSharedComposable } from '@vueuse/core'

import request from '@/config/axios'
import { useEmitt } from '@/hooks/web/useEmitt'
import { useTagsView } from '@/hooks/web/useTagsView'
import { getTenantId, getVisitTenantId, setVisitTenantId } from '@/utils/auth'
import { checkPermi } from '@/utils/permission'

/** 当前所在的公司（租户）；有「访问租户」权限时可切换 */
export const useTenant = createSharedComposable(() => {
  const { t } = useI18n()
  const message = useMessage()
  const tagsView = useTagsView()
  const { emitter } = useEmitt()

  const enabled = import.meta.env.VITE_APP_TENANT_ENABLE === 'true'
  const tenants = ref<TenantRespVO[]>([])
  const tenantId = ref<number>(Number(getVisitTenantId() || getTenantId()) || 0)

  const tenantName = computed(
    () => tenants.value.find((item) => item.id === tenantId.value)?.name ?? ''
  )
  const canSwitch = computed(
    () => enabled && tenants.value.length > 1 && checkPermi(['system:tenant:visit'])
  )

  async function loadTenants() {
    if (!enabled) {
      return
    }
    tenants.value =
      (await request.get<TenantRespVO[]>({ url: '/system/tenant/simple-list', silent: true })) || []
  }

  /** 切换访问租户：只保留当前标签页并刷新 */
  function switchTenant(tenant: TenantRespVO) {
    if (tenant.id === tenantId.value) {
      return
    }
    tenantId.value = tenant.id
    setVisitTenantId(tenant.id)
    // 先通知按租户保存数据的模块清空旧租户状态，再刷新当前页
    emitter.emit('tenant:change')
    tagsView.closeOther()
    tagsView.refreshPage()
    message.success(t('nav.tenantSwitched', { name: tenant.name }))
  }

  loadTenants().catch(() => {}) // 名称加载失败时显示系统名称

  return { tenants, tenantId, tenantName, canSwitch, switchTenant }
})
