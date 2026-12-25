<!-- 用户卡券 -->
<script setup lang="ts">
import { UserCouponProperty } from './config'

defineOptions({ name: 'UserCoupon' })
// 定义属性
defineProps<{ property: UserCouponProperty }>()

const items = [
  { label: '优惠券', icon: 'lucide:ticket-percent' },
  { label: '会员卡', icon: 'lucide:id-card' },
  { label: '领券中心', icon: 'lucide:gift' }
] // 编辑器里的示意内容，实际数据由会员端展示
</script>

<template>
  <div class="m-10px rounded-14px bg-white p-14px">
    <div class="mb-12px text-14px font-semibold text-[#1b2230]">我的卡券</div>
    <div class="flex justify-between">
      <div
        v-for="item in items"
        :key="item.label"
        class="flex flex-1 flex-col items-center gap-6px text-12px text-[#46536a]"
      >
        <Icon :icon="item.icon" :size="22" color="#46536a" />
        <span>{{ item.label }}</span>
      </div>
    </div>
  </div>
</template>
