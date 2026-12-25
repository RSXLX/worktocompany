<!-- 个人中心页 -->
<script lang="ts" setup>
import BasicInfo from './modules/basic-info.vue'
import ProfileUser from './modules/profile-user.vue'
import ResetPwd from './modules/reset-pwd.vue'
import UserSocial from './modules/user-social.vue'

const { t } = useI18n()
defineOptions({ name: 'Profile' })
const activeName = ref('basicInfo')
const profileUserRef = ref<InstanceType<typeof ProfileUser>>()

/** 处理基本信息更新成功 */
async function handleBasicInfoSuccess() {
  await profileUserRef.value?.refresh()
}
</script>

<template>
  <div class="profile-page">
    <ElCard shadow="never">
      <ProfileUser ref="profileUserRef" />
    </ElCard>
    <ElCard shadow="never">
      <ElTabs v-model="activeName">
        <ElTabPane :label="t('profile.info.basicInfo')" name="basicInfo">
          <BasicInfo class="profile-form" @success="handleBasicInfoSuccess" />
        </ElTabPane>
        <ElTabPane :label="t('profile.info.resetPwd')" name="resetPwd">
          <ResetPwd class="profile-form" />
        </ElTabPane>
        <ElTabPane :label="t('profile.info.userSocial')" name="userSocial">
          <UserSocial v-model:activeName="activeName" />
        </ElTabPane>
      </ElTabs>
    </ElCard>
  </div>
</template>

<style lang="scss" scoped>
.profile-page {
  display: grid;
  grid-template-columns: minmax(280px, 360px) minmax(0, 1fr);
  gap: 12px;
  align-items: start;
}

.profile-form {
  max-width: 520px;
  padding-top: 12px;
}

@media (width <= 900px) {
  .profile-page {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>
