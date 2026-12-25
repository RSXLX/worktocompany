<script lang="ts" setup>
const title = import.meta.env.VITE_APP_TITLE // 应用标题
</script>

<template>
  <view class="header flex flex-col px-32px pb-28px pt-[calc(env(safe-area-inset-top)+72px)]">
    <wd-img class="mb-20px" src="/static/logo.svg" width="52px" height="52px" mode="aspectFit" />
    <view class="text-26px text-[#333] font-semibold">
      {{ title }}
    </view>
  </view>
</template>
