<!-- 首页待办与异常提醒面板 -->
<script lang="ts" setup>
import type { MesHomeSummaryRespVO } from '@/api/mes/home'

import { checkPermi } from '@/utils/permission'

defineOptions({ name: 'HomeAlertPanel' })

const props = defineProps<{
  summary: MesHomeSummaryRespVO
}>()

const emit = defineEmits<{
  navigate: [name: string]
}>()

const alertItems = computed(() =>
  [
    {
      label: '安灯报警',
      desc: '未处置的安灯呼叫',
      icon: 'ep:warning-filled',
      routeName: 'MesProAndonRecord',
      permission: 'mes:pro-andon-record:query',
      count: props.summary.andonActiveCount,
      tone: 'plum' as const
    },
    {
      label: '设备维修',
      desc: '待处理的维修工单',
      icon: 'ep:set-up',
      routeName: 'MesDvRepair',
      permission: 'mes:dv-repair:query',
      count: props.summary.repairActiveCount,
      tone: 'ochre' as const
    },
    {
      label: '待排产工单',
      desc: '草稿状态的生产工单',
      icon: 'ep:document-checked',
      routeName: 'MesProWorkOrder',
      permission: 'mes:pro-work-order:query',
      count: props.summary.workOrderPrepareCount,
      tone: 'blue' as const
    }
  ].filter((item) => checkPermi([item.permission]))
) // 待办提醒列表：每项包含标签、描述、图标、目标路由名称、数量，按目标页面的查询权限过滤
</script>

<template>
  <ElCard shadow="never" class="h-full alert-card">
    <template #header>
      <div class="flex justify-between items-center">
        <span class="text-16px font-600">待办与异常</span>
      </div>
    </template>
    <div class="flex flex-col">
      <div
        v-for="item in alertItems"
        :key="item.label"
        class="flex items-center gap-12px px-20px py-16px cursor-pointer border-b border-b-[var(--el-border-color-lighter)] last:border-b-0 transition-colors hover:bg-[var(--el-fill-color-light)]"
        @click="emit('navigate', item.routeName)"
      >
        <IconTile :icon="item.icon" :size="38" :tone="item.tone" />
        <div class="flex-1 flex flex-col gap-2px">
          <span class="text-14px font-500">{{ item.label }}</span>
          <span class="text-12px color-[var(--el-text-color-placeholder)]">{{ item.desc }}</span>
        </div>
        <ElBadge :value="item.count" :hidden="!item.count" class="flex-shrink-0" />
      </div>
    </div>
  </ElCard>
</template>

<style lang="scss" scoped>
.alert-card {
  :deep(.el-card__body) {
    padding: 0;
  }
}
</style>
