<!-- 个人中心页 -->
<script lang="ts" setup>
import type { TenantRespVO } from '@/api/system/tenant'
import type { UserProfileRespVO } from '@/api/system/user/profile'

import { computed, onMounted, ref } from 'vue'

import { useDialog } from '@wot-ui/ui/components/wd-dialog'
import { useToast } from '@wot-ui/ui/components/wd-toast'
import { storeToRefs } from 'pinia'

import { getUserProfile } from '@/api/system/user/profile'
import { useAccess } from '@/hooks/useAccess'
import { LOGIN_PAGE } from '@/router/config'
import { useUserStore } from '@/store'
import { useDictStore } from '@/store/dict'
import { useTokenStore } from '@/store/token'

import TenantVisitPicker from './components/tenant-visit-picker.vue'

definePage({
  style: {
    navigationStyle: 'custom',
  },
})

const userStore = useUserStore()
const tokenStore = useTokenStore()
const dictStore = useDictStore()
const toast = useToast()
const dialog = useDialog()
const { hasAccessByCodes } = useAccess()
const { userInfo } = storeToRefs(userStore)
const userProfile = ref<UserProfileRespVO | null>(null) // 用户详细信息
const tenantEnabled = computed(() => import.meta.env.VITE_APP_TENANT_ENABLE === 'true') // 租户开关

/** 跳转到个人资料 */
function handleGoProfile() {
  uni.navigateTo({ url: '/pages-core/user/profile/index' })
}

/** 跳转到账号安全 */
function handleGoSecurity() {
  uni.navigateTo({ url: '/pages-core/user/security/index' })
}

/** 跳转到常见问题 */
function handleGoFaq() {
  uni.navigateTo({ url: '/pages-core/user/faq/index' })
}

/** 跳转到意见反馈 */
function handleGoFeedback() {
  uni.navigateTo({ url: '/pages-core/user/feedback/index' })
}

/** 跳转到应用设置 */
function handleGoSettings() {
  uni.navigateTo({ url: '/pages-core/user/settings/index' })
}

/** 切换当前访问的租户 */
async function handleTenantConfirm(tenant: TenantRespVO) {
  const currentTenantId = userStore.visitTenantId || userStore.tenantId
  if (tenant.id === currentTenantId) {
    return
  }
  const restoreLoginTenant = tenant.id === userStore.tenantId
  try {
    await dialog.confirm({
      title: '切换租户',
      msg: restoreLoginTenant
        ? `确定恢复访问登录租户「${tenant.name}」吗？`
        : `确定切换至租户「${tenant.name}」吗？切换后业务数据将按该租户展示。`,
    })
  } catch {
    return
  }
  // 访问租户只切换数据上下文，用户与权限仍沿用登录租户
  userStore.setVisitTenantId(restoreLoginTenant ? null : tenant.id)
  uni.$emit('tenant:change')
  dictStore.clearDictCache()
  void dictStore.loadDictCacheWithRetry()
  toast.success(restoreLoginTenant ? '已恢复登录租户' : `已切换至${tenant.name}`)
  setTimeout(() => {
    uni.reLaunch({ url: '/pages/index/index' })
  }, 500)
}

/** 退出登录 */
async function handleLogout() {
  try {
    await dialog.confirm({
      title: '提示',
      msg: '确定要退出登录吗？',
    })
  } catch {
    return
  }

  await tokenStore.logout()
  toast.success('退出登录成功')
  setTimeout(() => {
    uni.reLaunch({ url: LOGIN_PAGE })
  }, 500)
}

/** 初始化 */
onMounted(async () => {
  // 用户不存在时个人资料接口会报错，需先查询权限信息
  const permissionInfo = await userStore.fetchUserInfo()
  if (!permissionInfo) {
    await tokenStore.logout()
    toast.error('用户信息不存在，请重新登录')
    setTimeout(() => {
      uni.reLaunch({ url: LOGIN_PAGE })
    }, 500)
    return
  }
  userProfile.value = await getUserProfile()
})
</script>

<template>
  <view class="yd-page-container">
    <!-- 用户信息 -->
    <view class="user-head" @click="handleGoProfile">
      <yd-avatar :name="userInfo.nickname || userInfo.username" :src="userInfo.avatar" :size="128" />
      <view class="min-w-0 flex-1">
        <view class="truncate text-40rpx text-[#333] font-semibold">
          {{ userInfo.nickname || userInfo.username }}
        </view>
        <view class="mt-8rpx text-28rpx text-[#999]">
          {{ userProfile ? (userProfile.dept?.name || '暂无部门') : '' }}
        </view>
      </view>
      <wd-icon name="right" size="18px" color="var(--app-text-color-placeholder)" />
    </view>

    <!-- 菜单区域 -->
    <view class="mx-24rpx mt-8rpx pb-48rpx">
      <wd-cell-group custom-class="yd-cell-group" border>
        <TenantVisitPicker
          v-if="tenantEnabled && hasAccessByCodes(['system:tenant:visit'])"
          @confirm="handleTenantConfirm"
        >
          <template #default="{ value }">
            <wd-cell title="当前租户" :value="value" is-link>
              <template #prefix>
                <wd-icon name="home" size="20px" color="var(--app-text-color-regular)" class="mr-16rpx" />
              </template>
            </wd-cell>
          </template>
        </TenantVisitPicker>
        <wd-cell title="个人资料" is-link @click="handleGoProfile">
          <template #prefix>
            <wd-icon name="user" size="20px" color="var(--app-text-color-regular)" class="mr-16rpx" />
          </template>
        </wd-cell>
        <wd-cell title="账号安全" is-link @click="handleGoSecurity">
          <template #prefix>
            <wd-icon name="lock" size="20px" color="var(--app-text-color-regular)" class="mr-16rpx" />
          </template>
        </wd-cell>
      </wd-cell-group>
      <wd-cell-group custom-class="yd-cell-group mt-24rpx" border>
        <wd-cell title="常见问题" is-link @click="handleGoFaq">
          <template #prefix>
            <wd-icon name="exclamation-circle" size="20px" color="var(--app-text-color-regular)" class="mr-16rpx" />
          </template>
        </wd-cell>
        <wd-cell title="意见反馈" is-link @click="handleGoFeedback">
          <template #prefix>
            <wd-icon name="edit" size="20px" color="var(--app-text-color-regular)" class="mr-16rpx" />
          </template>
        </wd-cell>
        <wd-cell title="应用设置" is-link @click="handleGoSettings">
          <template #prefix>
            <wd-icon name="settings" size="20px" color="var(--app-text-color-regular)" class="mr-16rpx" />
          </template>
        </wd-cell>
      </wd-cell-group>
      <view class="mt-48rpx">
        <wd-button block variant="plain" type="danger" @click="handleLogout">
          退出登录
        </wd-button>
      </view>
    </view>
  </view>
</template>

<style lang="scss" scoped>
.user-head {
  display: flex;
  gap: 16px;
  align-items: center;
  padding: calc(env(safe-area-inset-top) + 32px) 24px 24px;
}
</style>
