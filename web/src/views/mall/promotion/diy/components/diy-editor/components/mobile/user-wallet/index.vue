<!-- 用户资产 -->
<script setup lang="ts">
import { UserWalletProperty } from './config'

defineOptions({ name: 'UserWallet' })
// 定义属性
defineProps<{ property: UserWalletProperty }>()

const items = [
  { label: '余额', value: '0.00' },
  { label: '积分', value: '0' },
  { label: '优惠券', value: '0' }
] // 编辑器里的示意内容，实际数据由会员端展示
</script>

<template>
  <div class="m-10px rounded-14px bg-white p-14px">
    <div class="mb-12px text-14px font-semibold text-[#1b2230]">我的资产</div>
    <div class="flex justify-between">
      <div
        v-for="item in items"
        :key="item.label"
        class="flex flex-1 flex-col items-center gap-6px text-12px text-[#46536a]"
      >
        <div class="text-18px font-semibold text-[#1b2230]">{{ item.value }}</div>
        <span>{{ item.label }}</span>
      </div>
    </div>
  </div>
</template>
