<script lang="ts" setup>
import type { UserProfileRespVO } from '@/api/system/user/profile'

import { formatDateTime } from '@/utils/date'
import { useUserStore } from '@/store/modules/user'
import { getUserProfile } from '@/api/system/user/profile'

import UserAvatar from './user-avatar.vue'

defineOptions({ name: 'ProfileUser' })

const { t } = useI18n()
const userStore = useUserStore()
const userInfo = ref<Partial<UserProfileRespVO>>({})

/** 加载个人资料 */
async function getUserInfo() {
  const users = await getUserProfile()
  userInfo.value = users
}

watch(
  () => userStore.getUser.avatar,
  (newAvatar) => {
    if (newAvatar && userInfo.value) {
      userInfo.value.avatar = newAvatar
    }
  }
)

/** 初始化 */
onMounted(getUserInfo)

const rows = computed(() => [
  { icon: 'lucide:user', label: t('profile.user.username'), value: userInfo.value.username },
  { icon: 'lucide:phone', label: t('profile.user.mobile'), value: userInfo.value.mobile },
  { icon: 'lucide:mail', label: t('profile.user.email'), value: userInfo.value.email },
  { icon: 'lucide:network', label: t('profile.user.dept'), value: userInfo.value.dept?.name },
  {
    icon: 'lucide:briefcase',
    label: t('profile.user.posts'),
    value: userInfo.value.posts?.map((post) => post.name).join('、')
  },
  {
    icon: 'lucide:shield',
    label: t('profile.user.roles'),
    value: userInfo.value.roles?.map((role) => role.name).join('、')
  },
  {
    icon: 'lucide:calendar',
    label: t('profile.user.createTime'),
    value: formatDateTime(userInfo.value.createTime)
  }
]) // 资料行

defineExpose({
  refresh: getUserInfo
})
</script>

<template>
  <div>
    <div class="mb-20px flex items-center gap-16px">
      <UserAvatar :img="userInfo?.avatar" :name="userInfo?.nickname" />
      <div class="min-w-0">
        <div class="truncate text-18px font-600">{{ userInfo?.nickname }}</div>
        <div class="mt-4px truncate text-13px text-[var(--el-text-color-secondary)]">
          {{ userInfo?.dept?.name }}
        </div>
      </div>
    </div>
    <dl class="m-0">
      <div v-for="row in rows" :key="row.icon" class="profile-row">
        <dt><Icon :icon="row.icon" :size="15" />{{ row.label }}</dt>
        <dd>{{ row.value || '—' }}</dd>
      </div>
    </dl>
  </div>
</template>

<style lang="scss" scoped>
.profile-row {
  display: flex;
  gap: 16px;
  padding: 11px 0;
  font-size: 13px;
  border-top: 1px solid var(--el-border-color-lighter);
  justify-content: space-between;

  dt {
    display: flex;
    flex: none;
    gap: 8px;
    align-items: center;
    color: var(--el-text-color-secondary);
  }

  dd {
    min-width: 0;
    margin: 0;
    text-align: right;
    overflow-wrap: anywhere;
  }
}
</style>
