<!-- 通讯录页 -->
<script lang="ts" setup>
import type { DeptSimpleRespVO } from '@/api/system/dept'
import type { UserRespVO, UserSimpleRespVO } from '@/api/system/user'

import { computed, onMounted, ref } from 'vue'

import { useToast } from '@wot-ui/ui/components/wd-toast'

import { getSimpleDeptList } from '@/api/system/dept'
import { getSimpleUserList, getUser } from '@/api/system/user'
import { findChildren, handleTree } from '@/utils/tree'

import Breadcrumb from './components/breadcrumb.vue'

type DeptTreeNode = DeptSimpleRespVO & { children?: DeptTreeNode[] } // 精简部门构成的树节点

definePage({
  style: {
    navigationBarTitleText: '',
    navigationStyle: 'custom',
  },
})

const loading = ref(false)
const deptList = ref<DeptTreeNode[]>([]) // 完整部门列表（树形结构）
const userList = ref<UserSimpleRespVO[]>([])
const toast = useToast()

const currentDeptId = ref(0)
const breadcrumbRef = ref<InstanceType<typeof Breadcrumb>>()
const contactActionVisible = ref(false)
const contactUser = ref<UserRespVO>() // 当前查看的用户
const contactActions = ref<Array<{ name: string, value: 'mobile' | 'email' }>>([])

const currentDeptList = computed(() => {
  if (currentDeptId.value === 0) {
    return deptList.value
  }
  return findChildren(deptList.value, currentDeptId.value)
})

const currentUserList = computed(() => {
  if (currentDeptId.value === 0) {
    // 根层级不显示用户，只显示部门
    return []
  }
  return userList.value.filter(item => item.deptId === currentDeptId.value)
})

/** 进入部门层级 */
function handleEnterDept(item: DeptTreeNode) {
  breadcrumbRef.value?.enter({ id: item.id!, name: item.name })
}

/** 点击用户：弹出联系方式 */
async function handleUserClick(item: UserSimpleRespVO) {
  const userInfo = await getUser(item.id!)
  const actions: Array<{ name: string, value: 'mobile' | 'email' }> = []
  if (userInfo?.mobile) {
    actions.push({ name: `手机：${userInfo.mobile}`, value: 'mobile' })
  }
  if (userInfo?.email) {
    actions.push({ name: `邮箱：${userInfo.email}`, value: 'email' })
  }
  if (!userInfo || actions.length === 0) {
    toast.show('暂无联系方式')
    return
  }
  contactUser.value = userInfo
  contactActions.value = actions
  contactActionVisible.value = true
}

/** 选择联系方式 */
function handleContactAction({ item }: { item: { value: 'mobile' | 'email' } }) {
  if (item.value === 'mobile' && contactUser.value?.mobile) {
    uni.makePhoneCall({ phoneNumber: contactUser.value.mobile })
  } else if (item.value === 'email' && contactUser.value?.email) {
    uni.setClipboardData({
      data: contactUser.value.email,
      success: () => {
        uni.hideToast()
        toast.success('邮箱已复制')
      },
    })
  }
}

/** 初始化 */
onMounted(async () => {
  loading.value = true
  try {
    // 获取部门列表
    const deptData = await getSimpleDeptList()
    deptList.value = handleTree(deptData)
    // 获取用户列表
    userList.value = await getSimpleUserList()
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <view class="yd-page-container">
    <!-- 导航栏 -->
    <wd-navbar
      title="通讯录"
      placeholder safe-area-inset-top fixed
    />

    <!-- 面包屑导航 -->
    <Breadcrumb ref="breadcrumbRef" v-model="currentDeptId" />

    <!-- 通讯录列表 -->
    <view class="p-24rpx">
      <!-- 部门列表 -->
      <view v-if="currentDeptList.length" class="contact-list">
        <view
          v-for="item in currentDeptList"
          :key="`dept-${item.id}`"
          class="contact-row"
          @click="handleEnterDept(item)"
        >
          <view class="contact-dept">
            <wd-icon name="folder" size="20px" />
          </view>
          <view class="min-w-0 flex-1">
            <view class="truncate text-30rpx text-[#333] font-medium">
              {{ item.name }}
            </view>
            <view v-if="item.children?.length" class="mt-4rpx text-24rpx text-[#999]">
              {{ item.children.length }} 个子部门
            </view>
          </view>
          <wd-icon name="right" size="16px" color="var(--app-text-color-placeholder)" />
        </view>
      </view>

      <!-- 用户列表 -->
      <view v-if="currentDeptList.length && currentUserList.length" class="px-8rpx pb-16rpx pt-32rpx text-26rpx text-[#999]">
        部门成员
      </view>
      <view v-if="currentUserList.length" class="contact-list">
        <view
          v-for="item in currentUserList"
          :key="`user-${item.id}`"
          class="contact-row"
          @click="handleUserClick(item)"
        >
          <yd-avatar :name="item.nickname" :src="item.avatar" :size="80" />
          <view class="min-w-0 flex-1 truncate text-30rpx text-[#333] font-medium">
            {{ item.nickname }}
          </view>
        </view>
      </view>

      <!-- 空状态 -->
      <view v-if="!loading && currentDeptList.length === 0 && currentUserList.length === 0" class="py-100rpx text-center">
        <wd-empty icon="content" tip="暂无数据" />
      </view>
    </view>

    <!-- 联系方式菜单 -->
    <wd-action-sheet
      v-model="contactActionVisible"
      :actions="contactActions"
      :title="contactUser?.nickname"
      @select="handleContactAction"
    />
  </view>
</template>

<style lang="scss" scoped>
.contact-list {
  overflow: hidden;
  background-color: var(--app-surface-color);
  border-radius: var(--app-card-radius);
  box-shadow: var(--app-ring);
}

.contact-row {
  display: flex;
  gap: 12px;
  align-items: center;
  height: 64px;
  padding: 0 14px;

  &:not(:first-child) {
    border-top: 1px solid var(--app-border-color-lighter);
  }

  &:active {
    background-color: var(--app-fill-color-light);
  }
}

.contact-dept {
  display: flex;
  flex: none;
  align-items: center;
  justify-content: center;
  width: 80rpx;
  height: 80rpx;
  color: var(--app-tone-1);
  background-color: var(--app-tone-1-tint);
  border-radius: 24rpx;
}
</style>
