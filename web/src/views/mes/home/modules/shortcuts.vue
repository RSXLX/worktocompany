<!-- 首页快捷入口网格 -->
<script lang="ts" setup>
import type { IconTone } from '@/components/icon-tile'

import { checkPermi } from '@/utils/permission'

defineOptions({ name: 'HomeShortcuts' })

const emit = defineEmits<{
  navigate: [name: string]
}>()

const shortcuts: {
  name: string
  icon: string
  routeName: string
  tone: IconTone
  permission: string
}[] = [
  {
    name: '生产工单',
    icon: 'ep:document',
    routeName: 'MesProWorkOrder',
    tone: 'blue',
    permission: 'mes:pro-work-order:query'
  },
  {
    name: '生产报工',
    icon: 'ep:edit',
    routeName: 'MesProFeedback',
    tone: 'teal',
    permission: 'mes:pro-feedback:query'
  },
  {
    name: '质量检验',
    icon: 'ep:search',
    routeName: 'MesQcIqc',
    tone: 'ochre',
    permission: 'mes:qc-iqc:query'
  },
  {
    name: '库存查询',
    icon: 'ep:box',
    routeName: 'MesWmMaterialStock',
    tone: 'rust',
    permission: 'mes:wm-material-stock:query'
  },
  {
    name: '设备管理',
    icon: 'ep:cpu',
    routeName: 'MesDvMachinery',
    tone: 'violet',
    permission: 'mes:dv-machinery:query'
  },
  {
    name: '生产任务',
    icon: 'ep:list',
    routeName: 'MesProTask',
    tone: 'blue',
    permission: 'mes:pro-task:query'
  },
  {
    name: '到货通知',
    icon: 'ep:van',
    routeName: 'MesWmArrivalNotice',
    tone: 'teal',
    permission: 'mes:wm-arrival-notice:query'
  },
  {
    name: '设备维修',
    icon: 'ep:set-up',
    routeName: 'MesDvRepair',
    tone: 'ochre',
    permission: 'mes:dv-repair:query'
  },
  {
    name: '流转卡',
    icon: 'ep:tickets',
    routeName: 'MesProCard',
    tone: 'plum',
    permission: 'mes:pro-card:query'
  }
] // 快捷入口列表，3×3 网格布局与工单状态分布面板等高
const accessibleShortcuts = computed(() =>
  shortcuts.filter((item) => checkPermi([item.permission]))
) // 按目标页面的查询权限过滤
</script>

<template>
  <ElCard shadow="never" class="h-full">
    <template #header>
      <div class="flex justify-between items-center">
        <span class="text-16px font-600">快捷入口</span>
      </div>
    </template>
    <ElRow :gutter="16">
      <ElCol v-for="item in accessibleShortcuts" :key="item.name" :span="8" class="mb-16px">
        <div
          class="flex flex-col items-center gap-8px cursor-pointer py-12px rounded-12px transition-colors hover:bg-[var(--el-fill-color-light)]"
          @click="emit('navigate', item.routeName)"
        >
          <IconTile :icon="item.icon" :size="44" :tone="item.tone" />
          <span class="text-13px color-[var(--el-text-color-regular)]">{{ item.name }}</span>
        </div>
      </ElCol>
    </ElRow>
  </ElCard>
</template>
