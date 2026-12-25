<!-- 快捷入口卡片 -->
<script lang="ts" setup>
import type { IconTone } from '@/components/icon-tile'

import { CardTitle } from '@/components/card'

defineOptions({ name: 'ShortcutCard' })

const router = useRouter()

const menuList: { name: string; icon: string; tone: IconTone; routerName: string }[] = [
  { name: '用户管理', icon: 'ep:user-filled', tone: 'plum', routerName: 'MemberUser' },
  {
    name: '商品管理',
    icon: 'fluent-mdl2:product',
    tone: 'rust',
    routerName: 'ProductSpu'
  },
  { name: '订单管理', icon: 'ep:list', tone: 'ochre', routerName: 'TradeOrder' },
  {
    name: '售后管理',
    icon: 'ri:refund-2-line',
    tone: 'teal',
    routerName: 'TradeAfterSale'
  },
  {
    name: '分销管理',
    icon: 'fa-solid:project-diagram',
    tone: 'violet',
    routerName: 'TradeBrokerageUser'
  },
  {
    name: '优惠券',
    icon: 'ep:ticket',
    tone: 'blue',
    routerName: 'PromotionCoupon'
  },
  {
    name: '拼团活动',
    icon: 'fa:group',
    tone: 'violet',
    routerName: 'PromotionBargainActivity'
  },
  {
    name: '佣金提现',
    icon: 'vaadin:money-withdraw',
    tone: 'rust',
    routerName: 'TradeBrokerageWithdraw'
  }
]

/**
 * 跳转到菜单对应页面
 *
 * @param routerName 路由页面组件的名称
 */
function handleMenuClick(routerName: string) {
  router.push({ name: routerName })
}
</script>

<template>
  <ElCard shadow="never">
    <template #header>
      <CardTitle title="快捷入口" />
    </template>
    <div class="grid grid-cols-4 gap-4px">
      <button
        v-for="menu in menuList"
        :key="menu.name"
        class="grid cursor-pointer justify-items-center gap-8px border-0 rounded-12px bg-transparent py-14px text-13px text-[var(--el-text-color-regular)] hover:bg-[var(--el-fill-color-light)]"
        type="button"
        @click="handleMenuClick(menu.routerName)"
      >
        <IconTile :icon="menu.icon" :size="42" :tone="menu.tone" />
        {{ menu.name }}
      </button>
    </div>
  </ElCard>
</template>
