<script setup lang="ts">
import type { OaPlanRespVO } from '@/api/oa/plan'

import { getPlanPage } from '@/api/oa/plan'
import { formatDate } from '@/utils/date'
import { getDictLabel } from '@/utils/dict'
import { DICT_TYPE } from '@/utils/constants'

import OaHomePanel from './oa-home-panel.vue'

defineOptions({ name: 'OaHomePlan' })

const { push } = useRouter() // 路由跳转
const loading = ref(false) // 区块加载中
const loadError = ref(false) // 区块加载失败
const list = ref<OaPlanRespVO[]>([]) // 计划列表

/** 查询当前区块数据 */
async function getList() {
  if (loading.value) {
    return
  }
  loading.value = true
  loadError.value = false
  try {
    list.value = (await getPlanPage({ pageNo: 1, pageSize: 2 })).list
  } catch {
    loadError.value = true
  } finally {
    loading.value = false
  }
}

/** 初始化 */
onMounted(getList)
</script>

<template>
  <OaHomePanel title="工作计划" v-loading="loading">
    <template #actions>
      <ElButton link type="primary" @click="push('/oa/plan/list')">更多</ElButton>
    </template>
    <div v-if="loadError" class="mb-12px text-13px text-[var(--el-color-danger)]">
      加载失败，
      <ElButton link type="primary" @click="getList">重新加载</ElButton>
    </div>
    <EmptyState v-if="!loading && !loadError && !list.length" compact title="还没有工作计划" />
    <div class="grid gap-4px">
      <NowRow
        v-for="item in list"
        :key="item.id"
        :note="item.endTime ? `${formatDate(item.endTime, 'M月D日')} 结束` : undefined"
        :tag="{ label: getDictLabel(DICT_TYPE.OA_PLAN_TYPE, item.type), tone: 'violet' }"
        :title="item.title ?? ''"
        icon="lucide:list-todo"
        tone="violet"
        @click="push('/oa/plan/list')"
      >
        <template #status>
          <DictTag :type="DICT_TYPE.OA_PLAN_STATUS" :value="item.status" />
        </template>
      </NowRow>
    </div>
  </OaHomePanel>
</template>
