<!-- 用户订单 -->
<script setup lang="ts">
import { UserOrderProperty } from './config'

defineOptions({ name: 'UserOrder' })
// 定义属性
defineProps<{ property: UserOrderProperty }>()

const items = [
  { label: '待付款', icon: 'lucide:wallet' },
  { label: '待发货', icon: 'lucide:package' },
  { label: '待收货', icon: 'lucide:truck' },
  { label: '待评价', icon: 'lucide:message-square' },
  { label: '售后', icon: 'lucide:rotate-ccw' }
] // 编辑器里的示意内容，实际数据由会员端展示
</script>

<template>
  <div class="m-10px rounded-14px bg-white p-14px">
    <div class="mb-12px text-14px font-semibold text-[#1b2230]">我的订单</div>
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
